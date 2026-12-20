from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.domain.generator import render_markdown_to_html
from backend.domain.models import (
    STAGE_DEFINITIONS,
    STAGE_ORDER,
    StageCode,
    StageStatus,
    WORKFLOW_STAGES,
    get_stage_definition,
)


class StageGateError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _parse_workflow_stage(stage_code_raw: str) -> StageCode:
    try:
        defn = get_stage_definition(stage_code_raw)
    except ValueError as exc:
        raise StageGateError(400, str(exc)) from exc
    if defn.code == StageCode.P00_INIT:
        raise StageGateError(400, "P00_INIT 단계는 초기 완료 상태이며 별도 승인/반려 대상이 아닙니다.")
    return defn.code


def render_progress_markdown_from_project(project_doc: Dict[str, Any]) -> str:
    topic = str(project_doc.get("topic", ""))
    code = str(project_doc.get("code", "CUSTOM_TOPIC"))
    user_id = str(project_doc.get("user_id", "default_user"))
    domain = str(project_doc.get("resolved_domain") or project_doc.get("domain") or "general")
    domain_name = str(project_doc.get("domain_name") or domain)
    tech_stack = str(project_doc.get("tech_stack", ""))
    current_stage_raw = str(project_doc.get("current_stage") or StageCode.P01_PLAN.value)
    completed = bool(project_doc.get("completed", False))
    stage_states: Dict[str, Dict[str, Any]] = project_doc.get("stage_states") or {}
    test_cases: List[str] = project_doc.get("test_cases") or []
    approval_history: List[Dict[str, Any]] = project_doc.get("approval_history") or []

    current_defn = STAGE_DEFINITIONS.get(StageCode(current_stage_raw), STAGE_DEFINITIONS[StageCode.P01_PLAN])
    cur_state = stage_states.get(current_defn.code.value) or {}
    cur_status = str(cur_state.get("status") or StageStatus.IN_PROGRESS.value)

    if completed:
        location_text = "`P06_DEPLOY` 승인 완료 (전체 6단계 파이프라인 종료)"
        prev_approval_text = "전 단계(`P01_PLAN` ~ `P06_DEPLOY`) 승인 완료"
        next_card_text = "없음 (최종 배포 승인 완료)"
        next_action_text = "최종 산출물 ZIP 내보내기 및 사후 모니터링을 수행한다."
    elif cur_status == StageStatus.REJECTED.value:
        reason = cur_state.get("rejected_reason") or "사유 미기록"
        location_text = f"`{current_defn.code.value}` 반려(`REJECTED`) — 수정 후 재검토 필요"
        prev_approval_text = f"`{current_defn.code.value}` 반려됨 (사유: {reason})"
        next_card_text = (
            f"`{STAGE_DEFINITIONS[current_defn.next_stage].card_path}` (`{current_defn.code.value}` 재승인 후 진입)"
            if current_defn.next_stage
            else "없음 (최종 단계)"
        )
        next_action_text = f"`{current_defn.card_path}` 기준으로 반려 사유({reason})를 보완한 뒤 재승인을 요청한다."
    else:
        idx = WORKFLOW_STAGES.index(current_defn.code) if current_defn.code in WORKFLOW_STAGES else 0
        prev_label = WORKFLOW_STAGES[idx - 1].value if idx > 0 else StageCode.P00_INIT.value
        location_text = f"`{current_defn.code.value}` 진행 중 (`{current_defn.title}`)"
        prev_approval_text = f"`{prev_label}` 승인 완료 / `{current_defn.code.value}` 검토 대기"
        next_card_text = (
            f"`{STAGE_DEFINITIONS[current_defn.next_stage].card_path}` (`{current_defn.code.value}` 승인 후 진입)"
            if current_defn.next_stage
            else "없음 (최종 배포 단계)"
        )
        next_action_text = (
            f"`{current_defn.card_path}`에 따라 `{current_defn.artifact_md}` 및 `{current_defn.artifact_html}`을 작성하고 검토·승인을 요청한다."
        )

    stage_rows = "\n".join(
        f"| `{STAGE_DEFINITIONS[s].code.value}` | {STAGE_DEFINITIONS[s].title} | "
        f"`{(stage_states.get(s.value) or {}).get('status', StageStatus.PENDING.value)}` | "
        f"{(stage_states.get(s.value) or {}).get('rejected_reason') or '-'} | "
        f"`{STAGE_DEFINITIONS[s].card_path}` |"
        for s in STAGE_ORDER
    )

    recent_history = approval_history[-5:]
    if recent_history:
        history_md = "\n".join(
            f"- [{ev.get('timestamp', '')}] `{ev.get('stage_code', '')}` **{ev.get('action', '')}** "
            f"(수행: `{ev.get('actor', 'user')}`"
            + (f", 사유: {ev.get('reason')}" if ev.get("reason") else "")
            + ")"
            for ev in recent_history
        )
    else:
        history_md = "- 초기 생성 완료 (`P00_INIT` 자동 승인, `P01_PLAN` 진행 중)"

    return f"""# 진행 상태 (PROGRESS) — {topic}

- **프로젝트:** {topic} (`{code}`)
- **요청 사용자 / 도메인:** `{user_id}` / `{domain}` ({domain_name})
- **확정 기술 스택:** `{tech_stack}`
- **현재 위치:** {location_text}
- **직전 단계 승인 여부:** {prev_approval_text}
- **현재 읽을 파일:** `AGENTS.md`(전역 카드), `PROGRESS.md`(상태 카드), `{current_defn.card_path}`
- **다음 단계 카드:** {next_card_text}

---

## 핵심 결정 요약 (최대 3줄)
1. 도메인 팩 `{domain}`과 기술 스택 `{tech_stack}`을 기준으로 6단계(`P01`~`P06`) 순차 승인 파이프라인을 운영한다.
2. 모든 작업 시작 시 전역 카드(`AGENTS.md`) → 상태 카드(`PROGRESS.md`) → 현재 단계 카드를 먼저 읽고, 스텁 없이 설계서 수준 산출물을 작성한다.
3. 테스트 단계(`P05_TEST`)에서는 SW공학 4대 테스트 기법(EP, BVA, ST/DT, Error Guessing)과 병합된 테스트 케이스 {len(test_cases)}건을 전수 검증한다.

---

## 단계별 승인 게이트 현황 (`P00` ~ `P06`)

| 단계 코드 | 단계명 | 현재 상태 | 반려 사유 | 실행 카드 |
| :--- | :--- | :---: | :--- | :--- |
{stage_rows}

---

## 최근 승인/반려 이력
{history_md}

---

## 다음 액션 및 세션 재개 지시문
- {next_action_text}
- 새 세션 재개 시 표준 명령: `@AGENTS.md, @PROGRESS.md와 현재 단계 카드만 읽고 다음 액션을 진행해 줘.`
"""


def _sync_progress_documents(project_doc: Dict[str, Any]) -> None:
    topic = str(project_doc.get("topic", "Project"))
    progress_md = render_progress_markdown_from_project(project_doc)
    progress_html = render_markdown_to_html(f"{topic} - PROGRESS", progress_md)

    docs = project_doc.setdefault("documents", {})
    docs["PROGRESS.md"] = {
        "relative_path": "PROGRESS.md",
        "doc_type": "markdown",
        "title": f"{topic} - PROGRESS",
        "stage_code": project_doc.get("current_stage", StageCode.P01_PLAN.value),
        "content": progress_md,
    }
    docs["PROGRESS.html"] = {
        "relative_path": "PROGRESS.html",
        "doc_type": "html",
        "title": f"{topic} - PROGRESS",
        "stage_code": project_doc.get("current_stage", StageCode.P01_PLAN.value),
        "content": progress_html,
    }


def approve_stage(
    project_doc: Dict[str, Any],
    stage_code_raw: str,
    approver: str = "user",
) -> Dict[str, Any]:
    """
    지정 단계를 승인(APPROVED)하고 다음 단계를 IN_PROGRESS로 해제한 뒤 PROGRESS.md/.html을 자동 갱신한다.
    - 직전 단계 미승인 건너뛰기: 409 Conflict 차단
    - 이미 승인된 단계 재승인: 409 Conflict 차단
    - 반려(REJECTED) 상태에서 재승인: 허용
    """
    stage = _parse_workflow_stage(stage_code_raw)
    updated = deepcopy(project_doc)
    stage_states: Dict[str, Dict[str, Any]] = updated.get("stage_states") or {}
    if stage.value not in stage_states:
        raise StageGateError(400, f"프로젝트에 단계 상태 정보가 없습니다: {stage.value}")

    stage_index = WORKFLOW_STAGES.index(stage)
    if stage_index > 0:
        prev_stage = WORKFLOW_STAGES[stage_index - 1]
        prev_status = (stage_states.get(prev_stage.value) or {}).get("status")
        if prev_status != StageStatus.APPROVED.value:
            raise StageGateError(
                409,
                f"직전 단계({prev_stage.value})가 승인되지 않아 {stage.value} 단계를 승인할 수 없습니다.",
            )

    current_state = stage_states[stage.value]
    cur_status = current_state.get("status")
    if cur_status == StageStatus.APPROVED.value:
        raise StageGateError(409, f"{stage.value} 단계는 이미 승인 완료되었습니다.")
    if cur_status not in (StageStatus.IN_PROGRESS.value, StageStatus.REJECTED.value):
        raise StageGateError(409, f"{stage.value} 단계는 현재 승인 가능한 상태({cur_status})가 아닙니다.")

    now_iso = datetime.now(timezone.utc).isoformat()
    actor = (approver or "user").strip() or "user"
    current_state["status"] = StageStatus.APPROVED.value
    current_state["approved_at"] = now_iso
    current_state["approved_by"] = actor
    current_state["rejected_reason"] = None

    next_stage: Optional[StageCode] = STAGE_DEFINITIONS[stage].next_stage
    if next_stage is not None:
        stage_states[next_stage.value]["status"] = StageStatus.IN_PROGRESS.value
        updated["current_stage"] = next_stage.value
        updated["completed"] = False
    else:
        updated["current_stage"] = stage.value
        updated["completed"] = True

    history = updated.setdefault("approval_history", [])
    history.append(
        {
            "action": "APPROVE",
            "stage_code": stage.value,
            "actor": actor,
            "reason": "",
            "timestamp": now_iso,
        }
    )

    _sync_progress_documents(updated)
    return updated


def reject_stage(
    project_doc: Dict[str, Any],
    stage_code_raw: str,
    reason: str,
    reviewer: str = "user",
) -> Dict[str, Any]:
    """
    지정 단계를 반려(REJECTED)하고 반려 사유를 기록한 뒤 PROGRESS.md/.html을 자동 갱신한다.
    - 반려 사유 빈 값/공백: 400 Bad Request 차단
    - 직전 단계 미승인 또는 PENDING 단계 반려: 409 Conflict 차단
    - 이미 APPROVED 완료된 단계 반려: 409 Conflict 차단
    """
    clean_reason = str(reason or "").strip()
    if not clean_reason:
        raise StageGateError(400, "반려 사유(reason)는 필수 입력입니다.")

    stage = _parse_workflow_stage(stage_code_raw)
    updated = deepcopy(project_doc)
    stage_states: Dict[str, Dict[str, Any]] = updated.get("stage_states") or {}
    if stage.value not in stage_states:
        raise StageGateError(400, f"프로젝트에 단계 상태 정보가 없습니다: {stage.value}")

    stage_index = WORKFLOW_STAGES.index(stage)
    if stage_index > 0:
        prev_stage = WORKFLOW_STAGES[stage_index - 1]
        prev_status = (stage_states.get(prev_stage.value) or {}).get("status")
        if prev_status != StageStatus.APPROVED.value:
            raise StageGateError(
                409,
                f"직전 단계({prev_stage.value})가 승인되지 않아 {stage.value} 단계를 반려할 수 없습니다.",
            )

    current_state = stage_states[stage.value]
    cur_status = current_state.get("status")
    if cur_status == StageStatus.APPROVED.value:
        raise StageGateError(409, f"이미 승인 완료된 단계({stage.value})는 반려할 수 없습니다.")
    if cur_status not in (StageStatus.IN_PROGRESS.value, StageStatus.REJECTED.value):
        raise StageGateError(409, f"{stage.value} 단계는 현재 반려 가능한 상태({cur_status})가 아닙니다.")

    now_iso = datetime.now(timezone.utc).isoformat()
    actor = (reviewer or "user").strip() or "user"
    current_state["status"] = StageStatus.REJECTED.value
    current_state["rejected_reason"] = clean_reason
    current_state["rejected_at"] = now_iso
    current_state["rejected_by"] = actor

    updated["current_stage"] = stage.value
    updated["completed"] = False

    history = updated.setdefault("approval_history", [])
    history.append(
        {
            "action": "REJECT",
            "stage_code": stage.value,
            "actor": actor,
            "reason": clean_reason,
            "timestamp": now_iso,
        }
    )

    _sync_progress_documents(updated)
    return updated
