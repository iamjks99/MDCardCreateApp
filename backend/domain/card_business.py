from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.core.log_core import ExecutionLogger
from backend.domain.generator import (
    ContentGenerator,
    create_content_generator,
    render_markdown_to_html,
)
from backend.domain.merge_engine import BASE_TEST_CASES as ENGINE_BASE_TEST_CASES
from backend.domain.merge_engine import merge_project_spec
from backend.domain.models import GeneratedCardBundle, STANDARD_CARD_SECTIONS

# 기존 v3 호출부(card_service.py / test_architecture.py) 하위 호환 상수
BASE_SECTIONS: List[str] = list(STANDARD_CARD_SECTIONS)
BASE_TEST_CASES: List[str] = list(ENGINE_BASE_TEST_CASES)


def build_merged_card_doc(
    base_stack: str,
    payload: Dict[str, Any],
    logger: ExecutionLogger,
) -> Dict[str, Any]:
    """
    기존 v3 호환 시그니처를 유지하면서 내부적으로 3계층 병합 엔진(merge_project_spec)을 실행한다.
    """
    spec = merge_project_spec(payload, logger=logger, base_stack_override=base_stack)
    return {
        "record_key": spec.record_key,
        "user_id": spec.user_id,
        "topic": spec.topic,
        "code": spec.code,
        "domain": spec.resolved_domain,
        "requested_domain": spec.requested_domain,
        "domain_fallback_used": spec.domain_fallback_used,
        "tech_stack": spec.tech_stack,
        "stack_reused_from_pack": spec.stack_reused_from_pack,
        "purpose": spec.purpose,
        "background": spec.background,
        "target_users": spec.target_users,
        "sections": list(BASE_SECTIONS),
        "constraints": list(spec.constraints),
        "requirements": list(spec.requirements),
        "test_cases": list(spec.test_cases),
        "change_history": [rec.to_dict() for rec in spec.change_history],
        "warnings": list(spec.warnings),
        "stage_states": spec.stage_states,
    }


def render_card_markdown(code: str, doc: Dict[str, Any]) -> str:
    sec_txt = "\n".join(f"- {s}" for s in doc["sections"])
    tc_txt = "\n".join(f"- {t}" for t in doc["test_cases"])
    history_items = doc.get("change_history") or []
    history_txt = (
        "\n".join(f"- {item.get('formatted', '')}" for item in history_items)
        if history_items
        else "- 기본 프리셋 유지"
    )
    return (
        f"# {doc['topic']} ({code})\n\n"
        f"- **사용자:** `{doc['user_id']}`\n"
        f"- **도메인:** `{doc.get('domain', 'general')}`\n"
        f"- **기술 스택:** `{doc['tech_stack']}`\n\n"
        f"## 변경 이력\n{history_txt}\n\n"
        f"## 표준 섹션\n{sec_txt}\n\n"
        f"## 테스트 케이스 ({len(doc['test_cases'])}건)\n{tc_txt}\n"
    )


def render_card_html(title: str, md_text: str) -> str:
    return render_markdown_to_html(title, md_text)


def generate_project_card_bundle(
    payload: Dict[str, Any],
    logger: Optional[ExecutionLogger] = None,
    generator: Optional[ContentGenerator] = None,
    generator_mode: str = "template",
) -> GeneratedCardBundle:
    """
    Phase 1 도메인 엔진 통합 진입점:
    1) 3계층 병합 엔진으로 MergedProjectSpec 생성
    2) ContentGenerator로 설계서 수준 표준 문서 세트(18개 문서 + 안전 설치 스크립트) 일괄 생성
    """
    spec = merge_project_spec(payload, logger=logger)
    active_mode = payload.get("generator_mode") or generator_mode
    active_generator = generator or create_content_generator(str(active_mode))
    return active_generator.generate_bundle(spec, logger=logger)
