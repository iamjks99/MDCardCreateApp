from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

from backend.core.log_core import ExecutionLogger
from backend.domain.domain_packs import resolve_domain_pack
from backend.domain.models import (
    MergeChangeRecord,
    MergedProjectSpec,
    ProjectInput,
    build_initial_stage_states,
)

BASE_INVARIANT_PRINCIPLES: Tuple[str, ...] = (
    "화면은 요약, 파일은 설계서 수준 디테일 (No Stubs)",
    "불변 규율(Base)과 가변 주제·도메인·스택(Domain Pack / REPLACE / APPEND) 분리 재사용",
    "계획 승인 전과 단계 완료 검토 시점의 일괄 질의 및 이중 승인 게이트 준수",
    "모든 작업 시작 전 전역 카드(AGENTS.md) -> 상태 카드(PROGRESS.md) -> 현재 단계 카드 선행 열람",
    "안전 설치 4대 원칙 준수, 로컬 단일 진실원천 유지 및 SW공학 4대 기법 테스트 검증",
)

BASE_TEST_CASES: Tuple[str, ...] = (
    "공통 카드 구조 및 필수 6개 섹션 생성 검증",
    "가변 입력(REPLACE/APPEND) 병합 결과 및 변경 이력 검증",
)

BASE_CONSTRAINTS: Tuple[str, ...] = (
    "모든 작업 시작 전 전역 카드(AGENTS.md), 상태 카드(PROGRESS.md), 현재 단계 카드를 먼저 읽는다.",
    "분석(P02)·설계(P03) 단계에서는 실제 소스 코드를 수정하지 않으며, 직전 단계 미승인 시 다음 단계로 건너뛰지 않는다.",
    "문서는 Markdown(.md)과 HTML(.html)로만 작성하며 .env·API 키 등 민감 정보를 코드·문서·로그·커밋에 노출하지 않는다.",
)

BASE_REQUIREMENTS: Tuple[str, ...] = (
    "표준 문서 세트(AGENTS.md, PROGRESS.md, SKILL.md, workflow/01~06 .md/.html) 일괄 생성",
    "I/O 및 DB 오류 발생 시 로그 기록 및 안전한 폴백 복구 경로 유지",
)


def _log(logger: Optional[ExecutionLogger], level: str, message: str, warnings: List[str]) -> None:
    if logger is not None:
        logger.write(level, message)
    if level.upper() == "WARN":
        warnings.append(message)


def _extract_override_entry(raw: Any) -> Tuple[str, str]:
    if isinstance(raw, dict):
        mode = str(raw.get("mode", "")).strip().upper()
        val = raw.get("value")
        value = str(val).strip() if val is not None else ""
        return mode, value
    if isinstance(raw, str):
        return "REPLACE", raw.strip()
    return "", ""


def _extract_append_value(item: Any) -> str:
    if isinstance(item, dict):
        val = item.get("value")
        return str(val).strip() if val is not None else ""
    if isinstance(item, str):
        return item.strip()
    return ""


def _dedupe_seed(items: Iterable[str]) -> List[str]:
    result: List[str] = []
    for raw in items:
        text = str(raw).strip()
        if text and text not in result:
            result.append(text)
    return result


def _apply_replace_field(
    topic: str,
    field_name: str,
    base_value: str,
    direct_value: str,
    overrides: Dict[str, Any],
    change_history: List[MergeChangeRecord],
    warnings: List[str],
    logger: Optional[ExecutionLogger],
) -> Tuple[str, bool]:
    """
    REPLACE 우선순위:
    1) overrides[field_name] (mode == 'REPLACE'일 때 유효값이면 교체 + 변경 이력, 빈 값이면 기본값 유지 + WARN)
    2) direct_value (최상위 직접 입력값이 있고 기본값과 다르면 교체 + 변경 이력)
    3) base_value 유지
    반환: (최종값, 기본값 유지 여부)
    """
    raw_ov = overrides.get(field_name)
    if raw_ov is not None:
        mode, new_val = _extract_override_entry(raw_ov)
        if mode == "REPLACE":
            if new_val:
                if new_val != base_value:
                    rec = MergeChangeRecord(
                        field=field_name,
                        mode="REPLACE",
                        before=base_value,
                        after=new_val,
                        note=f"{field_name} 사용자 REPLACE 적용",
                    )
                    change_history.append(rec)
                    _log(logger, "INFO", f"[{topic}] {field_name} REPLACE: {base_value} -> {new_val}", warnings)
                    return new_val, False
                _log(logger, "INFO", f"[{topic}] {field_name} REPLACE 입력값이 기본값과 동일하여 유지: {base_value}", warnings)
                return base_value, True
            _log(logger, "WARN", f"[{topic}] {field_name} REPLACE 값이 비어 있어 기본값 유지: {base_value}", warnings)
            return base_value, True
        if mode:
            _log(logger, "WARN", f"[{topic}] {field_name} 미지원 override mode('{mode}') 무시, 기본값 유지: {base_value}", warnings)

    if direct_value:
        if direct_value != base_value:
            rec = MergeChangeRecord(
                field=field_name,
                mode="REPLACE",
                before=base_value,
                after=direct_value,
                note=f"{field_name} 사용자 입력 반영",
            )
            change_history.append(rec)
            _log(logger, "INFO", f"[{topic}] {field_name} 사용자 입력 반영: {base_value} -> {direct_value}", warnings)
            return direct_value, False
        return base_value, True

    _log(logger, "INFO", f"[{topic}] {field_name} 기본값 유지: {base_value}", warnings)
    return base_value, True


def _apply_append_field(
    topic: str,
    field_name: str,
    seed_items: Iterable[str],
    appends: Dict[str, Any],
    change_history: List[MergeChangeRecord],
    warnings: List[str],
    logger: Optional[ExecutionLogger],
) -> List[str]:
    merged = _dedupe_seed(seed_items)
    raw_items = appends.get(field_name)
    if raw_items is None:
        return merged

    if not isinstance(raw_items, list):
        _log(logger, "WARN", f"[{topic}] {field_name} APPEND 입력 형식이 리스트가 아니어서 무시됨", warnings)
        return merged

    for item in raw_items:
        text = _extract_append_value(item)
        if not text:
            _log(logger, "WARN", f"[{topic}] 빈 APPEND {field_name} 항목 무시", warnings)
            continue
        if text in merged:
            _log(logger, "WARN", f"[{topic}] 중복 APPEND {field_name} 항목 제외: {text}", warnings)
            continue
        merged.append(text)
        change_history.append(
            MergeChangeRecord(
                field=field_name,
                mode="APPEND",
                before="",
                after=text,
                note=f"{field_name} 하단 누적 추가",
            )
        )
        _log(logger, "INFO", f"[{topic}] {field_name} APPEND 추가: {text}", warnings)

    return merged


def merge_project_spec(
    payload: Dict[str, Any] | ProjectInput,
    logger: Optional[ExecutionLogger] = None,
    base_stack_override: str = "",
) -> MergedProjectSpec:
    """
    3계층 병합 엔진:
    1) Base Template (불변)
    2) Domain Pack (프리셋, 미등록 도메인 시 general 폴백 + WARN)
    3) User Input (스택 고정 재사용 / REPLACE 변경 이력 / APPEND 누적·중복 제거)
    """
    project_input = (
        payload
        if isinstance(payload, ProjectInput)
        else ProjectInput.from_payload(payload, base_stack=base_stack_override)
    )

    warnings: List[str] = []
    change_history: List[MergeChangeRecord] = []

    domain_pack, fallback_used = resolve_domain_pack(project_input.domain, logger=logger)
    if fallback_used:
        warn_msg = f"미등록 도메인('{project_input.domain}') 입력: 'general' 프리셋으로 폴백 적용"
        warnings.append(warn_msg)
        change_history.append(
            MergeChangeRecord(
                field="domain",
                mode="FALLBACK",
                before=project_input.domain,
                after=domain_pack.key,
                note="미등록 도메인 폴백",
            )
        )

    # 기준 스택 결정: 명시적 base_stack이 있으면 우선, 없으면 Domain Pack 기본 스택(스택 고정 재사용)
    effective_base_stack = project_input.base_stack or domain_pack.default_tech_stack
    final_stack, kept_base_stack = _apply_replace_field(
        topic=project_input.topic,
        field_name="tech_stack",
        base_value=effective_base_stack,
        direct_value="",
        overrides=project_input.overrides,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )
    stack_reused_from_pack = kept_base_stack and (final_stack == domain_pack.default_tech_stack)

    final_purpose, _ = _apply_replace_field(
        topic=project_input.topic,
        field_name="purpose",
        base_value=domain_pack.default_purpose,
        direct_value=project_input.purpose,
        overrides=project_input.overrides,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )
    final_background, _ = _apply_replace_field(
        topic=project_input.topic,
        field_name="background",
        base_value=domain_pack.default_background,
        direct_value=project_input.background,
        overrides=project_input.overrides,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )
    final_target_users, _ = _apply_replace_field(
        topic=project_input.topic,
        field_name="target_users",
        base_value=domain_pack.default_target_users,
        direct_value=project_input.target_users,
        overrides=project_input.overrides,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )

    merged_constraints = _apply_append_field(
        topic=project_input.topic,
        field_name="constraints",
        seed_items=(*BASE_CONSTRAINTS, *domain_pack.default_constraints),
        appends=project_input.appends,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )
    merged_requirements = _apply_append_field(
        topic=project_input.topic,
        field_name="requirements",
        seed_items=(*BASE_REQUIREMENTS, *domain_pack.default_requirements),
        appends=project_input.appends,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )
    merged_test_cases = _apply_append_field(
        topic=project_input.topic,
        field_name="test_cases",
        seed_items=(*BASE_TEST_CASES, *domain_pack.base_test_cases),
        appends=project_input.appends,
        change_history=change_history,
        warnings=warnings,
        logger=logger,
    )

    return MergedProjectSpec(
        record_key=f"{project_input.user_id}:{project_input.topic}",
        user_id=project_input.user_id,
        topic=project_input.topic,
        code=project_input.code,
        requested_domain=project_input.domain or domain_pack.key,
        resolved_domain=domain_pack.key,
        domain_fallback_used=fallback_used,
        domain_pack=domain_pack,
        tech_stack=final_stack,
        stack_reused_from_pack=stack_reused_from_pack,
        purpose=final_purpose,
        background=final_background,
        target_users=final_target_users,
        constraints=merged_constraints,
        requirements=merged_requirements,
        test_cases=merged_test_cases,
        change_history=change_history,
        warnings=warnings,
        stage_states=build_initial_stage_states(),
    )
