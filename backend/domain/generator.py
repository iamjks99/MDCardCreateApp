from __future__ import annotations

from abc import ABC, abstractmethod
import html
import re
from typing import Dict, List, Optional

from backend.core.log_core import ExecutionLogger
from backend.domain.merge_engine import BASE_INVARIANT_PRINCIPLES
from backend.domain.models import (
    GeneratedCardBundle,
    GeneratedDocument,
    MergedProjectSpec,
    STAGE_DEFINITIONS,
    STAGE_ORDER,
    StageCode,
    WORKFLOW_STAGES,
)


def _format_inline_markdown(text: str) -> str:
    """HTML 이스케이프 후 안전한 인라인 마크다운(`code`, **bold**)만 변환한다."""
    escaped = html.escape(text, quote=True)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def _split_table_row(line: str) -> List[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = _split_table_row(stripped)
    return bool(cells) and all(bool(re.match(r"^:?-{3,}:?$", c)) for c in cells)


def render_markdown_to_html(title: str, md_text: str) -> str:
    """
    외부 의존성 없이 Python 표준 라이브러리만으로 동작하는 경량 Markdown -> HTML 변환기.
    - 모든 원문을 html.escape 처리하여 XSS를 차단한다.
    - 제목, 목록(ul/ol), 테이블, 코드 블록, 인용문, 수평선, 인라인 코드·볼드를 지원한다.
    """
    lines = md_text.splitlines()
    body_parts: List[str] = []
    idx = 0
    in_code_block = False
    code_lines: List[str] = []
    list_mode: Optional[str] = None  # "ul" | "ol"

    def _close_list() -> None:
        nonlocal list_mode
        if list_mode:
            body_parts.append(f"</{list_mode}>")
            list_mode = None

    while idx < len(lines):
        raw_line = lines[idx]
        stripped = raw_line.strip()

        if stripped.startswith("```"):
            _close_list()
            if in_code_block:
                code_body = html.escape("\n".join(code_lines), quote=False)
                body_parts.append(f"<pre><code>{code_body}</code></pre>")
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
                code_lines = []
            idx += 1
            continue

        if in_code_block:
            code_lines.append(raw_line)
            idx += 1
            continue

        if not stripped:
            _close_list()
            idx += 1
            continue

        if stripped == "---":
            _close_list()
            body_parts.append("<hr />")
            idx += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            _close_list()
            level = len(heading_match.group(1))
            content = _format_inline_markdown(heading_match.group(2))
            body_parts.append(f"<h{level}>{content}</h{level}>")
            idx += 1
            continue

        if stripped.startswith(">"):
            _close_list()
            quote_text = _format_inline_markdown(stripped.lstrip(">").strip())
            body_parts.append(f"<blockquote>{quote_text}</blockquote>")
            idx += 1
            continue

        if "|" in stripped and (idx + 1) < len(lines) and _is_table_separator(lines[idx + 1]):
            _close_list()
            headers = _split_table_row(stripped)
            idx += 2
            rows: List[List[str]] = []
            while idx < len(lines) and "|" in lines[idx].strip():
                rows.append(_split_table_row(lines[idx]))
                idx += 1
            th_html = "".join(f"<th>{_format_inline_markdown(h)}</th>" for h in headers)
            tr_html_list: List[str] = []
            for row in rows:
                padded = row + [""] * max(0, len(headers) - len(row))
                tds = "".join(f"<td>{_format_inline_markdown(c)}</td>" for c in padded[: len(headers)])
                tr_html_list.append(f"<tr>{tds}</tr>")
            body_parts.append(
                f"<table><thead><tr>{th_html}</tr></thead><tbody>{''.join(tr_html_list)}</tbody></table>"
            )
            continue

        ul_match = re.match(r"^[-*]\s+(.*)$", stripped)
        if ul_match:
            if list_mode != "ul":
                _close_list()
                list_mode = "ul"
                body_parts.append("<ul>")
            body_parts.append(f"<li>{_format_inline_markdown(ul_match.group(1))}</li>")
            idx += 1
            continue

        ol_match = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ol_match:
            if list_mode != "ol":
                _close_list()
                list_mode = "ol"
                body_parts.append("<ol>")
            body_parts.append(f"<li>{_format_inline_markdown(ol_match.group(1))}</li>")
            idx += 1
            continue

        _close_list()
        body_parts.append(f"<p>{_format_inline_markdown(stripped)}</p>")
        idx += 1

    if in_code_block:
        code_body = html.escape("\n".join(code_lines), quote=False)
        body_parts.append(f"<pre><code>{code_body}</code></pre>")
    _close_list()

    safe_title = html.escape(title, quote=True)
    rendered_body = "\n".join(body_parts)
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"ko\">\n"
        "<head>\n"
        "  <meta charset=\"UTF-8\">\n"
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
        f"  <title>{safe_title}</title>\n"
        "  <style>\n"
        "    :root { --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #475569; --border: #e2e8f0; --accent: #2563eb; }\n"
        "    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Malgun Gothic', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 28px 16px; line-height: 1.65; }\n"
        "    main { max-width: 960px; margin: 0 auto; background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 32px 36px; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04); }\n"
        "    h1 { margin-top: 0; border-bottom: 2px solid var(--accent); padding-bottom: 10px; font-size: 1.7rem; }\n"
        "    h2 { margin-top: 28px; border-bottom: 1px solid var(--border); padding-bottom: 6px; font-size: 1.25rem; color: #1e293b; }\n"
        "    h3 { margin-top: 20px; font-size: 1.05rem; color: #334155; }\n"
        "    blockquote { margin: 14px 0; padding: 10px 14px; border-left: 4px solid var(--accent); background: #eff6ff; color: #1e3a8a; border-radius: 4px; }\n"
        "    code { background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-family: Consolas, 'Courier New', monospace; font-size: 0.9em; }\n"
        "    pre { background: #0f172a; color: #f8fafc; padding: 14px 16px; border-radius: 8px; overflow-x: auto; }\n"
        "    pre code { background: transparent; color: inherit; padding: 0; }\n"
        "    table { width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 0.94rem; }\n"
        "    th, td { border: 1px solid var(--border); padding: 8px 10px; text-align: left; vertical-align: top; }\n"
        "    th { background: #f1f5f9; font-weight: 600; }\n"
        "    ul, ol { padding-left: 22px; }\n"
        "    li { margin: 4px 0; }\n"
        "    hr { border: none; border-top: 1px solid var(--border); margin: 24px 0; }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        "  <main>\n"
        f"{rendered_body}\n"
        "  </main>\n"
        "</body>\n"
        "</html>\n"
    )


class ContentGenerator(ABC):
    """카드·문서 번들 생성기 추상 인터페이스 (템플릿 MVP vs 향후 LLM 확장 슬롯 분리)."""

    name: str = "abstract"

    @abstractmethod
    def generate_bundle(
        self,
        spec: MergedProjectSpec,
        logger: Optional[ExecutionLogger] = None,
    ) -> GeneratedCardBundle:
        raise NotImplementedError


class TemplateContentGenerator(ContentGenerator):
    """
    1차 MVP 기본 구현: 외부 API 키 없이 로컬에서 결정론적으로 동작하며,
    설계서 수준(No Stubs)의 표준 문서 세트(9종 .md/.html + 안전 설치 스크립트)를 일괄 생성한다.
    """

    name: str = "template"

    def generate_bundle(
        self,
        spec: MergedProjectSpec,
        logger: Optional[ExecutionLogger] = None,
    ) -> GeneratedCardBundle:
        documents: Dict[str, GeneratedDocument] = {}

        def _add_md_and_html(
            md_path: str,
            title: str,
            md_content: str,
            stage_code: Optional[str] = None,
        ) -> None:
            html_path = md_path[:-3] + ".html" if md_path.endswith(".md") else md_path + ".html"
            html_content = render_markdown_to_html(title, md_content)
            documents[md_path] = GeneratedDocument(
                relative_path=md_path,
                doc_type="markdown",
                title=title,
                content=md_content,
                stage_code=stage_code,
            )
            documents[html_path] = GeneratedDocument(
                relative_path=html_path,
                doc_type="html",
                title=title,
                content=html_content,
                stage_code=stage_code,
            )

        _add_md_and_html("AGENTS.md", f"{spec.topic} - AGENTS", self._render_agents_md(spec))
        _add_md_and_html(
            "PROGRESS.md",
            f"{spec.topic} - PROGRESS",
            self._render_progress_md(spec),
            stage_code=StageCode.P00_INIT.value,
        )
        _add_md_and_html("SKILL.md", f"{spec.topic} - SKILL", self._render_skill_md(spec))

        for stage in WORKFLOW_STAGES:
            defn = STAGE_DEFINITIONS[stage]
            card_md = self._render_stage_card_md(spec, stage)
            _add_md_and_html(
                defn.card_path,
                f"{spec.topic} - {defn.code.value} {defn.title}",
                card_md,
                stage_code=stage.value,
            )

        script_path = "scripts/install_env.sh"
        documents[script_path] = GeneratedDocument(
            relative_path=script_path,
            doc_type="script",
            title=f"{spec.topic} - 안전 설치 스크립트",
            content=self._render_install_script(spec),
            stage_code=StageCode.P06_DEPLOY.value,
        )

        if logger is not None:
            logger.write(
                "INFO",
                f"[{spec.topic}] TemplateContentGenerator 표준 문서 세트 생성 완료 ({len(documents)}건)",
            )

        return GeneratedCardBundle(
            spec=spec,
            generator_name=self.name,
            documents=documents,
            warnings=list(spec.warnings),
        )

    def _render_change_history_block(self, spec: MergedProjectSpec) -> str:
        if not spec.change_history:
            return "- 기본 도메인 프리셋(`Domain Pack`) 설정을 변경 없이 재사용함 (스택 고정 재사용)."
        return "\n".join(f"- `{rec.field}`: {rec.format_history()}" for rec in spec.change_history)

    def _render_agents_md(self, spec: MergedProjectSpec) -> str:
        principles_md = "\n".join(
            f"{i}. **{p}**" for i, p in enumerate(BASE_INVARIANT_PRINCIPLES, start=1)
        )
        components_md = "\n".join(f"- {c}" for c in spec.domain_pack.architecture_components)
        constraints_md = "\n".join(f"- {c}" for c in spec.constraints)
        requirements_md = "\n".join(f"- {r}" for r in spec.requirements)
        history_md = self._render_change_history_block(spec)
        stage_rows = "\n".join(
            f"| `{STAGE_DEFINITIONS[s].code.value}` | {STAGE_DEFINITIONS[s].title} | {STAGE_DEFINITIONS[s].role_name} | `{STAGE_DEFINITIONS[s].card_path}` | `{STAGE_DEFINITIONS[s].artifact_md}` / `.html` |"
            for s in WORKFLOW_STAGES
        )
        domain_note = (
            f"`{spec.resolved_domain}` (요청 `{spec.requested_domain}` 미등록 → `general` 폴백 적용)"
            if spec.domain_fallback_used
            else f"`{spec.resolved_domain}` ({spec.domain_pack.name})"
        )
        stack_note = "스택 고정 재사용(Domain Pack 기본값 유지)" if spec.stack_reused_from_pack else "사용자 가변 입력 반영"

        return f"""# AGENTS.md — {spec.topic} 핵심 개발 사상 및 상시 규칙

> **최우선 원칙:** 코드보다 이 문서의 **개발 사상(원칙·역할 경계·승인 게이트·선행 열람 규율)**이 우선한다.
> 모든 작업과 단계 전환 전에는 반드시 **전역 카드(`AGENTS.md`) → 상태 카드(`PROGRESS.md`) → 현재 실행 단계 카드(`workflow/0X_*.md`)**를 먼저 읽고 행동한다.

---

## 1. 프로젝트 개요 및 3계층 병합 기준

- **프로젝트 코드 / 주제:** `{spec.code}` / **{spec.topic}**
- **요청 사용자:** `{spec.user_id}`
- **적용 도메인 팩:** {domain_note}
- **확정 기술 스택:** `{spec.tech_stack}` ({stack_note})
- **대상 사용자:** {spec.target_users}
- **개발 목적 (Why):** {spec.purpose}
- **추진 배경:** {spec.background}

### 3계층 병합 변경 이력
{history_md}

---

## 2. 핵심 개발 사상 (5대 불변 원칙)

{principles_md}

---

## 3. 6단계 순차 분리 실행 및 역할 경계

- 6단계(`P01_PLAN` ~ `P06_DEPLOY`)는 **순차 분리 실행**을 기본으로 하며, 6개 단계를 한 번에 동시 실행하지 않는다.
- **이중 승인 게이트:**
  1. 계획 승인 전 및 각 단계 완료 검토 시점(`검토 해주세요.`)에 모호한 사항과 결정 질문을 한 번에 일괄 질의하고, 사용자의 명시적 승인(`승인`/`진행`) 후 다음 단계로 이동한다.
  2. 직전 단계가 `APPROVED` 상태가 아니면 다음 단계로 건너뛸 수 없으며, 승인 시 즉시 `PROGRESS.md`를 갱신한다.
- **절대 금지 사항:** 분석(`P02`)·설계(`P03`) 단계의 코드 수정 금지 / 구현(`P04`) 단계의 미승인 기능 무단 추가 금지 / 요약 스텁(Stub) 작성 금지 / 민감 정보(`.env`, API 키) 노출 금지.

| 단계 코드 | 단계명 | 담당 역할 | 실행 카드 | 표준 산출물 |
| :--- | :--- | :--- | :--- | :--- |
{stage_rows}

---

## 4. 아키텍처 구성 및 프로젝트 제약·요구사항

### 핵심 아키텍처 계층
{components_md}

### 필수 제약사항 (Base + Domain + APPEND)
{constraints_md}

### 핵심 기능·비기능 요구사항 (Base + Domain + APPEND)
{requirements_md}

---

## 5. 완료 기준 (DoD) 및 작업 루프

- **4단계 작업 루프:** ① 시작(`AGENTS.md` → `PROGRESS.md` → 현재 단계 카드 열람) → ② 소단위 구현·검증(1기능/1수정 단위, `pytest -q` 실행) → ③ `PROGRESS.md` 3줄 요약 갱신 및 소단위 Git 커밋 → ④ 단계/세션 전환 시 컨텍스트 초기화.
- **완료 기준(DoD):**
  - 모든 문서는 Markdown(`.md`)과 HTML(`.html`)로만 작성한다(Word `.doc`/`.docx` 금지).
  - SW공학 4대 테스트 기법(**동등 분할, 경계값 분석, 상태 전이·결정 테이블, 오류 추정**) 테스트 전 항목 통과(실패 0건).
  - I/O 및 DB 오류 시 로그 기록과 폴백 복구 경로 유지, `SKILL.md` 안전 설치 4대 원칙 준수.
"""

    def _render_progress_md(self, spec: MergedProjectSpec) -> str:
        stage_rows = "\n".join(
            f"| `{STAGE_DEFINITIONS[s].code.value}` | {STAGE_DEFINITIONS[s].title} | `{spec.stage_states[s.value]['status']}` | `{STAGE_DEFINITIONS[s].card_path}` | `{STAGE_DEFINITIONS[s].artifact_md}` |"
            for s in STAGE_ORDER
        )
        return f"""# 진행 상태 (PROGRESS) — {spec.topic}

- **프로젝트:** {spec.topic} (`{spec.code}`)
- **요청 사용자 / 도메인:** `{spec.user_id}` / `{spec.resolved_domain}` ({spec.domain_pack.name})
- **확정 기술 스택:** `{spec.tech_stack}`
- **현재 위치:** `P01_PLAN` 진행 중 (`P00_INIT` 초기 메타·도메인 확정 완료)
- **직전 단계 승인 여부:** `P00_INIT` 승인 완료 / `P01_PLAN` 검토 대기
- **현재 읽을 파일:** `AGENTS.md`(전역 카드), `PROGRESS.md`(상태 카드), `workflow/01_PLAN_CARD.md`
- **다음 단계 카드:** `workflow/02_ANALYSIS_CARD.md` (`P01_PLAN` 승인 후 진입)

---

## 핵심 결정 요약 (최대 3줄)
1. 도메인 팩 `{spec.resolved_domain}`과 기술 스택 `{spec.tech_stack}`을 기준으로 6단계(`P01`~`P06`) 순차 승인 파이프라인을 운영한다.
2. 모든 작업 시작 시 전역 카드(`AGENTS.md`) → 상태 카드(`PROGRESS.md`) → 현재 단계 카드를 먼저 읽고, 스텁 없이 설계서 수준 산출물을 작성한다.
3. 테스트 단계(`P05_TEST`)에서는 SW공학 4대 테스트 기법(EP, BVA, ST/DT, Error Guessing)과 병합된 테스트 케이스 {len(spec.test_cases)}건을 전수 검증한다.

---

## 단계별 승인 게이트 현황 (`P00` ~ `P06`)

| 단계 코드 | 단계명 | 현재 상태 | 실행 카드 | 대표 산출물 |
| :--- | :--- | :---: | :--- | :--- |
{stage_rows}

---

## 다음 액션 및 세션 재개 지시문
- `workflow/01_PLAN_CARD.md`에 따라 `PLAN.md` 및 `PLAN.html`을 작성하고 검토·승인을 요청한다.
- 새 세션 재개 시 표준 명령: `@AGENTS.md, @PROGRESS.md와 현재 단계 카드만 읽고 다음 액션을 진행해 줘.`
"""

    def _render_skill_md(self, spec: MergedProjectSpec) -> str:
        check_rows = "\n".join(
            f"| {label} | `{chk}` | `{ver}` | `{hint}` |"
            for label, chk, ver, hint in spec.domain_pack.install_checks
        )
        return f"""# SKILL.md — {spec.topic} 반복 작업 및 안전 실행 절차

> 이 문서는 `{spec.topic}` (`{spec.code}`) 프로젝트에서 매 작업 단위마다 반복 실행하는 **환경 점검, 안전 설치 4대 원칙, 테스트, 실행, Git 소단위 커밋, 세션 초기화**의 단일 기준 절차입니다.

---

## 1. 사전 환경 점검 및 `.venv` 활성화 (필수 선행)
모든 Python 실행 명령 전에는 반드시 프로젝트 가상환경(`.venv`) 활성화와 Python 실행 경로를 먼저 점검한다.

### PowerShell
```powershell
if (Test-Path .\\.venv\\Scripts\\Activate.ps1) {{ .\\.venv\\Scripts\\Activate.ps1 }} else {{ Write-Host "[실패] .venv 확인 필요" }}
(Get-Command python).Source
python --version
```

### Git Bash
```bash
test -f .venv/Scripts/activate && source .venv/Scripts/activate || echo "[실패] .venv 확인 필요"
which python
python --version
```

- **Verification:** 실행 경로에 `.venv`가 포함되고 프로젝트 기준 Python 버전이 정상 출력되어야 한다.

---

## 2. 안전 설치 스크립트(`scripts/install_env.sh`) 4대 필수 원칙
환경 설치 스크립트를 실행·수정할 때는 아래 **안전 설치 4대 원칙**을 반드시 준수한다.

1. **폴더 생성 전 문의:** 대상 폴더가 존재하지 않으면 자동 생성하지 않고 사용자에게 먼저 `y/n`으로 문의한 뒤 승인 시에만 생성한다.
2. **기존 설치 확인:** 설치 전 명령어·버전 존재 여부를 먼저 점검하고, 이미 설치되어 있으면 건너뛴다(`SKIP`).
3. **단계별 확인:** 설치 항목이 여러 개일 때 항목마다 사용자에게 `y=설치 / n=건너뛰기 / q=종료`를 묻는다.
4. **설치 로그 기록:** 모든 점검·선택·설치 결과를 타임스탬프 로그(`logs/install_YYYYMMDD_HHMMSS.log`)에 기록한다.

### 도메인(`{spec.resolved_domain}`) 기본 점검 항목
| 점검 항목 | 존재 확인 명령 | 버전 확인 명령 | 설치 안내 힌트 |
| :--- | :--- | :--- | :--- |
{check_rows}

---

## 3. 단위·통합 테스트 실행 (`pytest`)
- 확정 기술 스택: `{spec.tech_stack}`
- 간결한 표준 출력(`-q`)과 명확한 종료 코드를 유지한다.

```powershell
$env:PYTHONPATH = "."
python -m pytest tests -q
```

- **Verification:** 기존 테스트 + SW공학 4대 테스트 기법 전 항목 통과(실패 0건). 실패 상태에서는 완료 보고하지 않는다.

---

## 4. 로컬 실행 및 헬스체크
```powershell
$env:PYTHONPATH = "."
python -m uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

- **Verification:** `/health` 정상 응답 및 핵심 엔드포인트/기능 동작 확인.

---

## 5. 작업 단위 종료: `PROGRESS.md` 갱신 및 Git 소단위 커밋
1. `PROGRESS.md`의 현재 위치, 승인 여부, 핵심 결정(3줄 이내), 다음 액션을 갱신한다.
2. 민감 정보(`.env`, API 키) 및 임시 산출물(`outputs/`, `.venv/`)이 제외되었는지 `git status`로 확인 후 관련 파일만 소단위 커밋한다.

```bash
git status
git diff --stat
git add <변경된_관련_파일만_지정>
git commit -m "[P0X] 간결한 작업 요약"
```

---

## 6. 세션 초기화(컨텍스트 리셋) 절차
- 단계가 전환되거나 컨텍스트가 길어지면 `PROGRESS.md` 갱신과 커밋을 완료한 뒤 새 세션에서 아래 문구로 재개한다.
  > `@AGENTS.md, @PROGRESS.md와 현재 단계 카드만 읽고 다음 액션을 진행해 줘.`
"""

    def _render_stage_card_md(self, spec: MergedProjectSpec, stage: StageCode) -> str:
        defn = STAGE_DEFINITIONS[stage]
        guide = spec.domain_pack.stage_guides[stage]
        stage_index = WORKFLOW_STAGES.index(stage)
        prev_stage = WORKFLOW_STAGES[stage_index - 1] if stage_index > 0 else None
        next_stage = defn.next_stage

        inputs: List[str] = [
            "`AGENTS.md` (전역 카드 — 핵심 사상·역할 경계·불변 규율, **필수 최우선 열람**)",
            "`PROGRESS.md` (상태 카드 — 현재 단계·승인 여부·핵심 결정, **필수 선행 열람**)",
            f"`{defn.card_path}` (현재 실행 단계 카드)",
        ]
        if prev_stage is not None:
            prev_defn = STAGE_DEFINITIONS[prev_stage]
            inputs.append(f"`{prev_defn.artifact_md}` (직전 단계 승인 완료 산출물)")
        if stage in (StageCode.P04_BUILD, StageCode.P05_TEST, StageCode.P06_DEPLOY):
            inputs.append("`SKILL.md` (환경 점검·안전 설치 4대 원칙·테스트·커밋 절차)")
        if next_stage is not None:
            next_defn = STAGE_DEFINITIONS[next_stage]
            inputs.append(f"`{next_defn.card_path}` (다음 단계 범위 확인용)")

        inputs_md = "\n".join(f"- {item}" for item in inputs)

        tasks_list = list(guide.key_tasks)
        if stage == StageCode.P01_PLAN:
            tasks_list.append(
                f"주제 **{spec.topic}**의 목적(`{spec.purpose}`)과 배경(`{spec.background}`)을 기준으로 1차 MVP와 확장 범위를 명세한다."
            )
            tasks_list.append("단계 산출물 완성 후 모호한 사항과 결정 질문을 검토 시점에 일괄 제시한다.")
        elif stage == StageCode.P02_ANALYSIS:
            tasks_list.append(
                f"확정 스택 `{spec.tech_stack}`과 도메인 `{spec.resolved_domain}` 기준으로 제약사항 {len(spec.constraints)}건·요구사항 {len(spec.requirements)}건의 영향 범위와 예외 케이스를 분석한다."
            )
        elif stage == StageCode.P03_DESIGN:
            tasks_list.append(
                f"확정 스택 `{spec.tech_stack}`에 맞춰 모듈 구조, 데이터/JSON 계약, 상태 전이, 에러·폴백 흐름과 소단위 구현 순서를 설계한다."
            )
        elif stage == StageCode.P04_BUILD:
            tasks_list.append(
                "승인된 설계 범위 내에서 소단위로 구현하고, 매 단위마다 `.venv` 활성화 확인 후 `pytest tests -q` 회귀 테스트와 소단위 Git 커밋을 수행한다."
            )
        elif stage == StageCode.P06_DEPLOY:
            tasks_list.append(
                "`scripts/install_env.sh`가 `SKILL.md`의 안전 설치 4대 원칙(폴더 생성 전 문의, 기존 설치 SKIP, 항목별 y/n/q, 타임스탬프 로그)을 준수하는지 최종 검증한다."
            )

        tasks_md = "\n".join(f"{i}. {t}" for i, t in enumerate(tasks_list, start=1))

        forbidden_list = list(guide.forbidden_notes)
        forbidden_list.append("전역 카드(`AGENTS.md`)와 상태 카드(`PROGRESS.md`)를 확인하지 않고 임의로 작업을 진행하지 않는다.")
        forbidden_list.append("산출물 파일을 빈약한 요약 스텁(Stub)으로 축약하거나, 사용자 승인 없이 다음 단계로 넘어가지 않는다.")
        forbidden_md = "\n".join(f"- {item}" for item in forbidden_list)

        deliverable_md = "\n".join(f"{i}. {item}" for i, item in enumerate(guide.deliverable_points, start=1))

        verification_list = list(guide.verification_points)
        if next_stage is not None:
            verification_list.append(
                f"사용자 명시적 승인(`승인`/`진행`) 획득 시 `PROGRESS.md` 상태를 `{next_stage.value}`로 갱신한다."
            )
        else:
            verification_list.append("사용자 최종 배포 승인 후 `PROGRESS.md`를 완료 상태로 기록하고 릴리즈 커밋을 남긴다.")
        verification_md = "\n".join(f"- {item}" for item in verification_list)

        extra_section = ""
        if stage == StageCode.P05_TEST:
            extra_section = self._render_p05_sw_testing_section(spec)
        elif stage == StageCode.P01_PLAN:
            extra_section = (
                "\n### 프로젝트 컨텍스트 및 병합 기준\n"
                f"- **주제 / 도메인:** {spec.topic} (`{spec.resolved_domain}`)\n"
                f"- **확정 기술 스택:** `{spec.tech_stack}`\n"
                f"- **대상 사용자:** {spec.target_users}\n"
                f"- **변경 이력:**\n{self._render_change_history_block(spec)}\n"
            )

        return f"""# 단계 카드 {defn.code.value}: {defn.title} — {spec.topic}

> **단계 초점 ({spec.domain_pack.name}):** {guide.focus}

## 역할
{defn.role_name}로서 **{spec.topic}**(`{spec.code}`) 프로젝트의 `{defn.code.value}` 단계를 책임지고, 불변 규율(`AGENTS.md`)과 도메인 기준(`{spec.resolved_domain}`)에 따라 설계서 수준의 산출물을 완성한다.

## 입력 (읽을 파일)
{inputs_md}

## 해야 할 일
{tasks_md}
{extra_section}
## 하지 말아야 할 일
{forbidden_md}

## 산출물
대상 파일: `{defn.artifact_md}` 및 `{defn.artifact_html}` (Word `.doc`/`.docx` 금지)
{deliverable_md}

## 완료 및 승인 기준
{verification_md}
"""

    def _render_p05_sw_testing_section(self, spec: MergedProjectSpec) -> str:
        sw = spec.domain_pack.sw_test_focus
        ep_items = " / ".join(sw["EP"])
        bva_items = " / ".join(sw["BVA"])
        st_dt_items = " / ".join(sw["ST_DT"])
        eg_items = " / ".join(sw["EG"])

        tc_rows = "\n".join(
            f"| TC-{idx:02d} | {tc} | 자동화 테스트 (`pytest`) | 대기 |"
            for idx, tc in enumerate(spec.test_cases, start=1)
        )

        return f"""
### SW공학 4대 테스트 기법 적용 명세 (필수)

| 기법명 | 핵심 검증 대상 및 도메인 시나리오 (`{spec.resolved_domain}`) | 합격 기준 |
| :--- | :--- | :--- |
| **1. 동등 분할 (Equivalence Partitioning, EP)** | {ep_items} | 유효 파티션 정상 처리 및 무효 파티션 안전 차단·폴백 |
| **2. 경계값 분석 (Boundary Value Analysis, BVA)** | {bva_items} | 0/1/최대·경계 단계(P01/P06)에서 오동작 0건 |
| **3. 상태 전이 및 결정 테이블 (State Transition & Decision Table)** | {st_dt_items} | 미승인 건너뛰기 차단, 반려 후 재승인, 옵션 조합 전수 일치 |
| **4. 오류 추정 (Error Guessing)** | {eg_items} | 동시성·I/O 실패 폴백·XSS 방어·스텁(누락 섹션) 0건 |

### 병합된 프로젝트 테스트 케이스 체크리스트 ({len(spec.test_cases)}건)

| ID | 테스트 케이스 | 검증 수단 | 상태 |
| :---: | :--- | :---: | :---: |
{tc_rows}
"""

    def _render_install_script(self, spec: MergedProjectSpec) -> str:
        check_lines = "\n".join(
            f'check_item "{label}" "{chk}" "{ver}" "{hint}"'
            for label, chk, ver, hint in spec.domain_pack.install_checks
        )
        safe_code = re.sub(r"[^A-Za-z0-9_.-]+", "_", spec.code)
        return f"""#!/usr/bin/env bash
# {spec.topic} ({safe_code}) 안전 환경 설치 스크립트
# SKILL.md 안전 설치 4대 원칙 준수:
# 1) 폴더 생성 전 문의 (y/n)  2) 기존 설치 확인 후 SKIP
# 3) 항목별 단계 확인 (y/n/q) 4) 타임스탬프 설치 로그 기록 (logs/install_YYYYMMDD_HHMMSS.log)
set -u

TARGET_DIR="${{TARGET_DIR:-./{safe_code}}}"
VENV_DIR="${{TARGET_DIR}}/.venv"

# [원칙 1] 대상 폴더 미존재 시 자동 생성 금지 -> 사용자 문의 후 승인 시 생성
if [ ! -d "$TARGET_DIR" ]; then
    read -r -p "[확인] 대상 폴더($TARGET_DIR)가 없습니다. 생성할까요? (y/n): " CREATE_ANS
    if [[ "$CREATE_ANS" =~ ^[Yy]$ ]]; then
        mkdir -p "$TARGET_DIR" || {{ echo "[오류] 폴더 생성 실패"; exit 1; }}
    else
        echo "[중단] 폴더 생성이 취소되었습니다."
        exit 0
    fi
fi

# [원칙 4] 타임스탬프 설치 로그 기록 준비
LOG_DIR="$TARGET_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/install_$(date '+%Y%m%d_%H%M%S').log"
touch "$LOG_FILE"

log_msg() {{
    local m="[$(date '+%Y-%m-%d %H:%M:%S')] $1"
    echo "$m"
    echo "$m" >> "$LOG_FILE"
}}

# [원칙 2 & 3] 기존 설치 확인(SKIP) 후 미설치 항목마다 y/n/q 확인
check_item() {{
    local label="$1"
    local chk="$2"
    local ver="$3"
    local cmd_hint="$4"

    log_msg "[점검] $label 기존 설치 확인 중..."
    if eval "$chk" >/dev/null 2>&1; then
        local v
        v=$(eval "$ver" 2>&1 | head -n 1)
        log_msg "[SKIP] 이미 설치됨: $label ($v)"
        return 0
    fi

    read -r -p "[$label] 미설치입니다. 설치 안내/실행을 진행할까요? (y=설치 / n=건너뛰기 / q=종료): " ans
    case "$ans" in
        [Yy]) log_msg "[선택-Y] $label -> $cmd_hint" ;;
        [Qq]) log_msg "[종료] 사용자 중단"; exit 0 ;;
        *) log_msg "[선택-N] $label 건너뜀" ;;
    esac
}}

log_msg "=== {spec.topic} ({safe_code}) 안전 설치 점검 시작 ==="
{check_lines}
log_msg "=== 안전 설치 점검 완료 | 로그: $LOG_FILE ==="
"""


class LLMContentGenerator(ContentGenerator):
    """
    향후 외부 LLM(Gemini / OpenAI 등) 연동을 위한 확장 슬롯.
    외부 API 키 미설정 시 fallback_to_template=True이면 TemplateContentGenerator로 안전 폴백한다.
    """

    name: str = "llm"

    def __init__(
        self,
        provider: str = "gemini",
        api_key: str = "",
        fallback_to_template: bool = True,
    ) -> None:
        self.provider = provider
        self.api_key = api_key.strip()
        self.fallback_to_template = fallback_to_template
        self._fallback = TemplateContentGenerator()

    def generate_bundle(
        self,
        spec: MergedProjectSpec,
        logger: Optional[ExecutionLogger] = None,
    ) -> GeneratedCardBundle:
        if not self.fallback_to_template:
            raise NotImplementedError(
                f"LLMContentGenerator(provider={self.provider})는 아직 외부 API 연동 전 확장 슬롯입니다."
            )

        warn_msg = (
            f"[{spec.topic}] LLMContentGenerator(provider={self.provider}) 미연동 상태: "
            "TemplateContentGenerator로 안전 폴백 수행"
        )
        if logger is not None:
            logger.write("WARN", warn_msg)

        bundle = self._fallback.generate_bundle(spec, logger=logger)
        bundle.generator_name = "llm_fallback_template"
        bundle.warnings.append(warn_msg)
        return bundle


def create_content_generator(
    mode: str = "template",
    *,
    provider: str = "gemini",
    api_key: str = "",
    fallback_to_template: bool = True,
) -> ContentGenerator:
    normalized = (mode or "template").strip().lower()
    if normalized == "template":
        return TemplateContentGenerator()
    if normalized == "llm":
        return LLMContentGenerator(
            provider=provider,
            api_key=api_key,
            fallback_to_template=fallback_to_template,
        )
    raise ValueError(f"지원하지 않는 generator_mode 입니다: {mode}")
