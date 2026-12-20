from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class StageCode(str, Enum):
    P00_INIT = "P00_INIT"
    P01_PLAN = "P01_PLAN"
    P02_ANALYSIS = "P02_ANALYSIS"
    P03_DESIGN = "P03_DESIGN"
    P04_BUILD = "P04_BUILD"
    P05_TEST = "P05_TEST"
    P06_DEPLOY = "P06_DEPLOY"


class StageStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


STAGE_ORDER: Tuple[StageCode, ...] = (
    StageCode.P00_INIT,
    StageCode.P01_PLAN,
    StageCode.P02_ANALYSIS,
    StageCode.P03_DESIGN,
    StageCode.P04_BUILD,
    StageCode.P05_TEST,
    StageCode.P06_DEPLOY,
)

WORKFLOW_STAGES: Tuple[StageCode, ...] = (
    StageCode.P01_PLAN,
    StageCode.P02_ANALYSIS,
    StageCode.P03_DESIGN,
    StageCode.P04_BUILD,
    StageCode.P05_TEST,
    StageCode.P06_DEPLOY,
)

STANDARD_CARD_SECTIONS: Tuple[str, ...] = (
    "역할",
    "입력 (읽을 파일)",
    "해야 할 일",
    "하지 말아야 할 일",
    "산출물",
    "완료 및 승인 기준",
)


@dataclass(frozen=True)
class StageDefinition:
    code: StageCode
    order: int
    title: str
    card_path: str
    artifact_md: str
    artifact_html: str
    role_name: str
    next_stage: Optional[StageCode]


STAGE_DEFINITIONS: Dict[StageCode, StageDefinition] = {
    StageCode.P00_INIT: StageDefinition(
        code=StageCode.P00_INIT,
        order=0,
        title="0. 진행 전 (초기 메타·도메인 확정)",
        card_path="PROGRESS.md",
        artifact_md="PROGRESS.md",
        artifact_html="PROGRESS.html",
        role_name="오케스트레이터(Orchestrator)",
        next_stage=StageCode.P01_PLAN,
    ),
    StageCode.P01_PLAN: StageDefinition(
        code=StageCode.P01_PLAN,
        order=1,
        title="1. 계획 (PLAN)",
        card_path="workflow/01_PLAN_CARD.md",
        artifact_md="PLAN.md",
        artifact_html="PLAN.html",
        role_name="기획자(Planner)",
        next_stage=StageCode.P02_ANALYSIS,
    ),
    StageCode.P02_ANALYSIS: StageDefinition(
        code=StageCode.P02_ANALYSIS,
        order=2,
        title="2. 분석 (ANALYSIS)",
        card_path="workflow/02_ANALYSIS_CARD.md",
        artifact_md="ANALYSIS.md",
        artifact_html="ANALYSIS.html",
        role_name="분석가(Analyst)",
        next_stage=StageCode.P03_DESIGN,
    ),
    StageCode.P03_DESIGN: StageDefinition(
        code=StageCode.P03_DESIGN,
        order=3,
        title="3. 설계 (DESIGN)",
        card_path="workflow/03_DESIGN_CARD.md",
        artifact_md="DESIGN.md",
        artifact_html="DESIGN.html",
        role_name="설계자(Architect)",
        next_stage=StageCode.P04_BUILD,
    ),
    StageCode.P04_BUILD: StageDefinition(
        code=StageCode.P04_BUILD,
        order=4,
        title="4. 구현 (BUILD)",
        card_path="workflow/04_BUILD_CARD.md",
        artifact_md="BUILD_LOG.md",
        artifact_html="BUILD_LOG.html",
        role_name="구현자(Builder)",
        next_stage=StageCode.P05_TEST,
    ),
    StageCode.P05_TEST: StageDefinition(
        code=StageCode.P05_TEST,
        order=5,
        title="5. 테스트 (TEST)",
        card_path="workflow/05_TEST_CARD.md",
        artifact_md="TEST_REPORT.md",
        artifact_html="TEST_REPORT.html",
        role_name="검증자(QA/Tester)",
        next_stage=StageCode.P06_DEPLOY,
    ),
    StageCode.P06_DEPLOY: StageDefinition(
        code=StageCode.P06_DEPLOY,
        order=6,
        title="6. 배포 (DEPLOY)",
        card_path="workflow/06_DEPLOY_CARD.md",
        artifact_md="DEPLOY_CHECKLIST.md",
        artifact_html="DEPLOY_CHECKLIST.html",
        role_name="배포 관리자(Release/Ops)",
        next_stage=None,
    ),
}


def get_stage_definition(code: StageCode | str) -> StageDefinition:
    if isinstance(code, StageCode):
        return STAGE_DEFINITIONS[code]
    try:
        enum_code = StageCode(str(code).strip().upper())
    except ValueError as exc:
        raise ValueError(f"유효하지 않은 단계 코드입니다: {code}") from exc
    return STAGE_DEFINITIONS[enum_code]


def build_initial_stage_states() -> Dict[str, Dict[str, Any]]:
    states: Dict[str, Dict[str, Any]] = {}
    for stage in STAGE_ORDER:
        defn = STAGE_DEFINITIONS[stage]
        if stage == StageCode.P00_INIT:
            status = StageStatus.APPROVED.value
        elif stage == StageCode.P01_PLAN:
            status = StageStatus.IN_PROGRESS.value
        else:
            status = StageStatus.PENDING.value
        states[stage.value] = {
            "stage_code": stage.value,
            "order": defn.order,
            "title": defn.title,
            "card_path": defn.card_path,
            "artifact_md": defn.artifact_md,
            "status": status,
            "approved_at": None,
            "rejected_reason": None,
        }
    return states


@dataclass
class MergeChangeRecord:
    field: str
    mode: str
    before: str
    after: str
    note: str = ""

    def format_history(self) -> str:
        if self.mode == "REPLACE":
            return f"[변경 이력: {self.before} -> {self.after}]"
        if self.mode == "FALLBACK":
            return f"[도메인 폴백: {self.before} -> {self.after}]"
        if self.mode == "APPEND":
            return f"[항목 추가({self.field}): {self.after}]"
        return f"[{self.mode}({self.field}): {self.after}]"

    def to_dict(self) -> Dict[str, str]:
        return {
            "field": self.field,
            "mode": self.mode,
            "before": self.before,
            "after": self.after,
            "note": self.note,
            "formatted": self.format_history(),
        }


@dataclass(frozen=True)
class DomainStageGuide:
    focus: str
    key_tasks: Tuple[str, ...]
    forbidden_notes: Tuple[str, ...]
    deliverable_points: Tuple[str, ...]
    verification_points: Tuple[str, ...]


@dataclass(frozen=True)
class DomainPack:
    key: str
    name: str
    summary: str
    default_tech_stack: str
    default_purpose: str
    default_background: str
    default_target_users: str
    architecture_components: Tuple[str, ...]
    default_constraints: Tuple[str, ...]
    default_requirements: Tuple[str, ...]
    base_test_cases: Tuple[str, ...]
    sw_test_focus: Dict[str, Tuple[str, ...]]
    stage_guides: Dict[StageCode, DomainStageGuide]
    install_checks: Tuple[Tuple[str, str, str, str], ...]


@dataclass
class ProjectInput:
    topic: str
    user_id: str = "default_user"
    code: str = "CUSTOM_TOPIC"
    domain: str = "general"
    purpose: str = ""
    background: str = ""
    target_users: str = ""
    base_stack: str = ""
    overrides: Dict[str, Any] = field(default_factory=dict)
    appends: Dict[str, Any] = field(default_factory=dict)
    generator_mode: str = "template"

    @classmethod
    def from_payload(cls, payload: Dict[str, Any], base_stack: str = "") -> "ProjectInput":
        if not isinstance(payload, dict):
            raise ValueError("입력 payload는 dict 형식이어야 합니다.")
        raw_topic = payload.get("topic")
        topic = str(raw_topic).strip() if raw_topic is not None else ""
        if not topic:
            raise ValueError("topic 값이 비어 있습니다.")

        raw_user = payload.get("user_id")
        user_id = (str(raw_user).strip() if raw_user is not None else "") or "default_user"

        raw_code = payload.get("code")
        code = (str(raw_code).strip() if raw_code is not None else "") or "CUSTOM_TOPIC"

        raw_domain = payload.get("domain")
        domain = str(raw_domain).strip() if raw_domain is not None else ""

        overrides = payload.get("overrides")
        appends = payload.get("appends")

        return cls(
            topic=topic,
            user_id=user_id,
            code=code,
            domain=domain,
            purpose=str(payload.get("purpose") or "").strip(),
            background=str(payload.get("background") or "").strip(),
            target_users=str(payload.get("target_users") or "").strip(),
            base_stack=str(payload.get("base_stack") or base_stack or "").strip(),
            overrides=overrides if isinstance(overrides, dict) else {},
            appends=appends if isinstance(appends, dict) else {},
            generator_mode=str(payload.get("generator_mode") or "template").strip().lower() or "template",
        )


@dataclass
class MergedProjectSpec:
    record_key: str
    user_id: str
    topic: str
    code: str
    requested_domain: str
    resolved_domain: str
    domain_fallback_used: bool
    domain_pack: DomainPack
    tech_stack: str
    stack_reused_from_pack: bool
    purpose: str
    background: str
    target_users: str
    constraints: List[str]
    requirements: List[str]
    test_cases: List[str]
    change_history: List[MergeChangeRecord]
    warnings: List[str] = field(default_factory=list)
    stage_states: Dict[str, Dict[str, Any]] = field(default_factory=build_initial_stage_states)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_key": self.record_key,
            "user_id": self.user_id,
            "topic": self.topic,
            "code": self.code,
            "requested_domain": self.requested_domain,
            "resolved_domain": self.resolved_domain,
            "domain_name": self.domain_pack.name,
            "domain_fallback_used": self.domain_fallback_used,
            "tech_stack": self.tech_stack,
            "stack_reused_from_pack": self.stack_reused_from_pack,
            "purpose": self.purpose,
            "background": self.background,
            "target_users": self.target_users,
            "constraints": list(self.constraints),
            "requirements": list(self.requirements),
            "test_cases": list(self.test_cases),
            "change_history": [rec.to_dict() for rec in self.change_history],
            "warnings": list(self.warnings),
            "stage_states": self.stage_states,
        }


@dataclass
class GeneratedDocument:
    relative_path: str
    doc_type: str  # "markdown" | "html" | "script"
    title: str
    content: str
    stage_code: Optional[str] = None

    def to_meta_dict(self) -> Dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "doc_type": self.doc_type,
            "title": self.title,
            "stage_code": self.stage_code,
            "size_bytes": len(self.content.encode("utf-8")),
        }


@dataclass
class GeneratedCardBundle:
    spec: MergedProjectSpec
    generator_name: str
    documents: Dict[str, GeneratedDocument]
    warnings: List[str] = field(default_factory=list)

    def get_markdown_paths(self) -> List[str]:
        return [p for p, d in self.documents.items() if d.doc_type == "markdown"]

    def get_html_paths(self) -> List[str]:
        return [p for p, d in self.documents.items() if d.doc_type == "html"]

    def get_script_paths(self) -> List[str]:
        return [p for p, d in self.documents.items() if d.doc_type == "script"]

    def to_summary_dict(self) -> Dict[str, Any]:
        return {
            "generator_name": self.generator_name,
            "spec": self.spec.to_dict(),
            "document_count": len(self.documents),
            "markdown_count": len(self.get_markdown_paths()),
            "html_count": len(self.get_html_paths()),
            "script_count": len(self.get_script_paths()),
            "files": [doc.to_meta_dict() for doc in self.documents.values()],
            "warnings": list(self.warnings),
        }
