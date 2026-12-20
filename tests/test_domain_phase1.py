from pathlib import Path
import pytest

from backend.core.log_core import ExecutionLogger
from backend.domain.card_business import (
    build_merged_card_doc,
    generate_project_card_bundle,
    render_card_html,
    render_card_markdown,
)
from backend.domain.domain_packs import DOMAIN_PACKS, PRESET_SAMPLES, list_domain_packs
from backend.domain.generator import (
    LLMContentGenerator,
    TemplateContentGenerator,
    create_content_generator,
)
from backend.domain.merge_engine import merge_project_spec
from backend.domain.models import (
    STAGE_DEFINITIONS,
    STAGE_ORDER,
    STANDARD_CARD_SECTIONS,
    StageCode,
    StageStatus,
    WORKFLOW_STAGES,
    get_stage_definition,
)


def _make_logger(tmp_path: Path, name: str = "phase1.log") -> ExecutionLogger:
    return ExecutionLogger(tmp_path / name)


# ---------------------------------------------------------------------------
# 1. 동등 분할 (Equivalence Partitioning, EP)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("domain_key", ["web_app", "data_ai", "workflow_automation", "general"])
def test_ep_valid_registered_domains_and_stack_reuse(tmp_path: Path, domain_key: str):
    logger = _make_logger(tmp_path, f"ep_{domain_key}.log")
    bundle = generate_project_card_bundle(
        {
            "code": f"PROJ_{domain_key.upper()}",
            "user_id": "tester_ep",
            "domain": domain_key,
            "topic": f"{domain_key} 표준 자동화 프로젝트",
            "purpose": "주제와 목적만 입력해 검증된 기본 스택을 재사용한다.",
            "background": "반복 개발 규율을 범용 재사용하기 위한 테스트.",
        },
        logger=logger,
    )
    assert bundle.spec.resolved_domain == domain_key
    assert bundle.spec.domain_fallback_used is False
    assert bundle.spec.tech_stack == DOMAIN_PACKS[domain_key].default_tech_stack
    assert bundle.spec.stack_reused_from_pack is True
    assert bundle.generator_name == "template"
    assert len(list_domain_packs()) == 4


def test_ep_valid_preset_samples_all_generate(tmp_path: Path):
    logger = _make_logger(tmp_path, "ep_presets.log")
    for sample in PRESET_SAMPLES:
        bundle = generate_project_card_bundle(sample, logger=logger)
        assert bundle.spec.topic == sample["topic"]
        assert bundle.spec.resolved_domain == sample["domain"]
        assert len(bundle.get_markdown_paths()) == 9
        assert len(bundle.get_html_paths()) == 9
        assert len(bundle.get_script_paths()) == 1


@pytest.mark.parametrize("invalid_topic", ["", "   ", None])
def test_ep_invalid_empty_topic_raises(tmp_path: Path, invalid_topic):
    logger = _make_logger(tmp_path, "ep_invalid_topic.log")
    with pytest.raises(ValueError, match="topic"):
        merge_project_spec({"topic": invalid_topic, "domain": "web_app"}, logger=logger)


def test_ep_invalid_unregistered_domain_falls_back_to_general_with_warn(tmp_path: Path):
    logger = _make_logger(tmp_path, "ep_unknown_domain.log")
    spec = merge_project_spec(
        {
            "topic": "신규 양자 컴퓨팅 스케줄러",
            "domain": "quantum_unknown",
            "user_id": "tester_ep",
        },
        logger=logger,
    )
    log_path = logger.flush()
    log_text = log_path.read_text(encoding="utf-8")

    assert spec.resolved_domain == "general"
    assert spec.domain_fallback_used is True
    assert any("[WARN]" in line and "quantum_unknown" in line for line in log_text.splitlines())
    assert any(rec.mode == "FALLBACK" and rec.after == "general" for rec in spec.change_history)


def test_ep_invalid_generator_mode_and_stage_code():
    with pytest.raises(ValueError, match="generator_mode"):
        create_content_generator("unsupported_mode")
    with pytest.raises(ValueError, match="유효하지 않은 단계 코드"):
        get_stage_definition("P99_UNKNOWN")


def test_ep_llm_generator_slot_fallback_and_strict_mode(tmp_path: Path):
    logger = _make_logger(tmp_path, "ep_llm.log")
    spec = merge_project_spec({"topic": "LLM 슬롯 테스트", "domain": "general"}, logger=logger)

    llm_fallback = LLMContentGenerator(provider="gemini", fallback_to_template=True)
    bundle = llm_fallback.generate_bundle(spec, logger=logger)
    assert bundle.generator_name == "llm_fallback_template"
    assert len(bundle.documents) == 19
    assert any("안전 폴백" in w for w in bundle.warnings)

    llm_strict = LLMContentGenerator(provider="gemini", fallback_to_template=False)
    with pytest.raises(NotImplementedError):
        llm_strict.generate_bundle(spec, logger=logger)


# ---------------------------------------------------------------------------
# 2. 경계값 분석 (Boundary Value Analysis, BVA)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("topic_len", [1, 255, 300])
def test_bva_topic_length_boundaries(tmp_path: Path, topic_len: int):
    logger = _make_logger(tmp_path, f"bva_len_{topic_len}.log")
    topic = "가" * topic_len
    bundle = generate_project_card_bundle({"topic": topic, "domain": "general"}, logger=logger)
    assert bundle.spec.topic == topic
    assert topic in bundle.documents["AGENTS.md"].content


@pytest.mark.parametrize("append_count", [0, 1, 12])
def test_bva_append_counts(tmp_path: Path, append_count: int):
    logger = _make_logger(tmp_path, f"bva_append_{append_count}.log")
    baseline = merge_project_spec({"topic": "기준선", "domain": "general"}, logger=logger)
    extra_tcs = [{"value": f"추가 검증 시나리오 {i}"} for i in range(append_count)]
    spec = merge_project_spec(
        {
            "topic": "경계값 테스트",
            "domain": "general",
            "appends": {"test_cases": extra_tcs},
        },
        logger=logger,
    )
    assert len(spec.test_cases) == len(baseline.test_cases) + append_count


def test_bva_duplicate_append_and_blank_replace(tmp_path: Path):
    logger = _make_logger(tmp_path, "bva_dup_blank.log")
    spec = merge_project_spec(
        {
            "topic": "중복·공백 경계 테스트",
            "domain": "web_app",
            "overrides": {"tech_stack": {"mode": "REPLACE", "value": "   "}},
            "appends": {
                "test_cases": [
                    {"value": "동일 중복 케이스"},
                    {"value": "동일 중복 케이스"},
                    {"value": "동일 중복 케이스"},
                    {"value": "   "},
                    {"value": ""},
                ]
            },
        },
        logger=logger,
    )
    log_text = logger.flush().read_text(encoding="utf-8")

    assert spec.tech_stack == DOMAIN_PACKS["web_app"].default_tech_stack
    assert spec.test_cases.count("동일 중복 케이스") == 1
    assert not any(rec.field == "tech_stack" and rec.mode == "REPLACE" for rec in spec.change_history)
    assert log_text.count("중복 APPEND test_cases 항목 제외") == 2
    assert log_text.count("빈 APPEND test_cases 항목 무시") == 2
    assert "REPLACE 값이 비어 있어 기본값 유지" in log_text


def test_bva_stage_boundaries_p00_p01_p06():
    p00 = STAGE_DEFINITIONS[StageCode.P00_INIT]
    p01 = STAGE_DEFINITIONS[StageCode.P01_PLAN]
    p06 = STAGE_DEFINITIONS[StageCode.P06_DEPLOY]

    assert p00.order == 0 and p00.next_stage == StageCode.P01_PLAN
    assert p01.order == 1 and p01.next_stage == StageCode.P02_ANALYSIS
    assert p06.order == 6 and p06.next_stage is None


# ---------------------------------------------------------------------------
# 3. 상태 전이 및 결정 테이블 (State Transition & Decision Table Testing)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "domain_in,replace_val,append_vals,expected_domain,expect_replace_hist,expect_warn",
    [
        # 등록 도메인 × REPLACE 유효 × APPEND 신규 -> 변경 이력 O, 경고 X
        ("web_app", "CustomStack v1", [{"value": "신규 TC 1"}], "web_app", True, False),
        # 등록 도메인 × REPLACE 유효 × APPEND 중복 -> 변경 이력 O, 경고 O
        ("web_app", "CustomStack v2", [{"value": "중복 TC"}, {"value": "중복 TC"}], "web_app", True, True),
        # 등록 도메인 × REPLACE 빈값 × APPEND 신규 -> 기본 스택 유지, 변경 이력 X, 경고 O
        ("data_ai", "", [{"value": "신규 AI TC"}], "data_ai", False, True),
        # 등록 도메인 × REPLACE 생략 × APPEND 없음 -> 스택 고정 재사용, 변경 이력 X, 경고 X
        ("workflow_automation", None, [], "workflow_automation", False, False),
        # 미등록 도메인 × REPLACE 유효 × APPEND 신규 -> general 폴백 + 변경 이력 O + 경고 O
        ("unknown_domain", "Rust + SQLite", [{"value": "폴백 TC"}], "general", True, True),
        # 미등록 도메인 × REPLACE 빈값 × APPEND 공백 -> general 폴백 + 기본 스택 + 경고 O
        ("unknown_domain", "  ", [{"value": "  "}], "general", False, True),
    ],
)
def test_decision_table_domain_replace_append_matrix(
    tmp_path: Path,
    domain_in: str,
    replace_val,
    append_vals,
    expected_domain: str,
    expect_replace_hist: bool,
    expect_warn: bool,
):
    logger = _make_logger(tmp_path, "dt_matrix.log")
    overrides = {} if replace_val is None else {"tech_stack": {"mode": "REPLACE", "value": replace_val}}
    spec = merge_project_spec(
        {
            "topic": "결정 테이블 검증 주제",
            "domain": domain_in,
            "overrides": overrides,
            "appends": {"test_cases": append_vals},
        },
        logger=logger,
    )
    assert spec.resolved_domain == expected_domain

    replace_records = [r for r in spec.change_history if r.field == "tech_stack" and r.mode == "REPLACE"]
    assert bool(replace_records) is expect_replace_hist
    if expect_replace_hist:
        formatted = replace_records[0].format_history()
        assert formatted.startswith("[변경 이력: ") and " -> " in formatted and formatted.endswith("]")
        assert spec.tech_stack == replace_val
    else:
        assert spec.tech_stack == DOMAIN_PACKS[expected_domain].default_tech_stack

    assert bool(spec.warnings) is expect_warn


def test_state_transition_stage_chain_and_initial_states(tmp_path: Path):
    logger = _make_logger(tmp_path, "st_chain.log")
    spec = merge_project_spec({"topic": "상태 체인 검증", "domain": "workflow_automation"}, logger=logger)

    # P00 -> P01 -> ... -> P06 단일 체인 무결성
    visited = []
    cur = StageCode.P00_INIT
    while cur is not None:
        visited.append(cur)
        cur = STAGE_DEFINITIONS[cur].next_stage
    assert tuple(visited) == STAGE_ORDER

    assert spec.stage_states["P00_INIT"]["status"] == StageStatus.APPROVED.value
    assert spec.stage_states["P01_PLAN"]["status"] == StageStatus.IN_PROGRESS.value
    for stage in WORKFLOW_STAGES[1:]:
        assert spec.stage_states[stage.value]["status"] == StageStatus.PENDING.value


# ---------------------------------------------------------------------------
# 4. 오류 추정 (Error Guessing) & No Stubs / 규율 검증
# ---------------------------------------------------------------------------


def test_error_guessing_xss_escape_and_malformed_inputs(tmp_path: Path):
    logger = _make_logger(tmp_path, "eg_xss.log")
    malicious_topic = '<script>alert("xss")</script> & <b>보안 테스트</b>'
    bundle = generate_project_card_bundle(
        {
            "topic": malicious_topic,
            "domain": "web_app",
            "overrides": None,
            "appends": {"test_cases": "not-a-list"},
        },
        logger=logger,
    )
    assert any("리스트가 아니어서 무시됨" in w for w in bundle.warnings)
    for html_path in bundle.get_html_paths():
        html_content = bundle.documents[html_path].content
        assert "<script>" not in html_content
        assert "&lt;script&gt;" in html_content


def test_error_guessing_no_stubs_standard_bundle_and_rules(tmp_path: Path):
    logger = _make_logger(tmp_path, "eg_no_stubs.log")
    sample = PRESET_SAMPLES[0]
    bundle = generate_project_card_bundle(sample, logger=logger)

    expected_md_paths = {
        "AGENTS.md",
        "PROGRESS.md",
        "SKILL.md",
        "workflow/01_PLAN_CARD.md",
        "workflow/02_ANALYSIS_CARD.md",
        "workflow/03_DESIGN_CARD.md",
        "workflow/04_BUILD_CARD.md",
        "workflow/05_TEST_CARD.md",
        "workflow/06_DEPLOY_CARD.md",
    }
    assert set(bundle.get_markdown_paths()) == expected_md_paths
    assert set(bundle.get_html_paths()) == {p[:-3] + ".html" for p in expected_md_paths}
    assert bundle.get_script_paths() == ["scripts/install_env.sh"]
    assert len(bundle.documents) == 19

    # 1) 모든 workflow 카드(01~06)에 6개 표준 섹션 + 전역/상태/현재 카드 선행 열람 명시 + 비-스텁 길이 검증
    for stage in WORKFLOW_STAGES:
        card_path = STAGE_DEFINITIONS[stage].card_path
        md = bundle.documents[card_path].content
        assert len(md) >= 600, f"{card_path} 내용이 스텁 수준으로 너무 짧습니다."
        for section in STANDARD_CARD_SECTIONS:
            assert f"## {section}" in md, f"{card_path}에서 필수 섹션 '{section}' 누락"
        assert "AGENTS.md" in md and "PROGRESS.md" in md and card_path in md

    # 2) AGENTS.md에 변경 이력([변경 이력: 기존값 -> 신규값]) 및 선행 열람 규칙 포함
    agents_md = bundle.documents["AGENTS.md"].content
    assert "[변경 이력:" in agents_md
    assert "전역 카드(`AGENTS.md`)" in agents_md
    assert "상태 카드(`PROGRESS.md`)" in agents_md

    # 3) 05_TEST_CARD.md에 SW공학 4대 테스트 기법 및 병합된 모든 test_cases 포함
    test_card_md = bundle.documents["workflow/05_TEST_CARD.md"].content
    for keyword in ("동등 분할", "경계값 분석", "상태 전이", "결정 테이블", "오류 추정"):
        assert keyword in test_card_md
    for tc in bundle.spec.test_cases:
        assert tc in test_card_md

    # 4) SKILL.md 및 scripts/install_env.sh에 안전 설치 4대 원칙 포함
    skill_md = bundle.documents["SKILL.md"].content
    install_sh = bundle.documents["scripts/install_env.sh"].content
    for kw in ("폴더 생성 전 문의", "기존 설치 확인", "단계별 확인", "설치 로그 기록"):
        assert kw in skill_md
    for sh_kw in ("CREATE_ANS", "[SKIP]", "y=설치 / n=건너뛰기 / q=종료", "logs/install_"):
        assert sh_kw in install_sh


def test_backward_compatibility_v3_card_business_helpers(tmp_path: Path):
    logger = _make_logger(tmp_path, "compat_v3.log")
    doc = build_merged_card_doc(
        "FastAPI + Python",
        {
            "user_id": "u1",
            "topic": "하위 호환 테스트",
            "overrides": {"tech_stack": {"mode": "REPLACE", "value": "FastAPI + SQLite"}},
            "appends": {"test_cases": [{"value": "호환 케이스"}]},
        },
        logger,
    )
    assert doc["record_key"] == "u1:하위 호환 테스트"
    assert doc["tech_stack"] == "FastAPI + SQLite"
    assert "호환 케이스" in doc["test_cases"]
    md = render_card_markdown("COMPAT", doc)
    html_out = render_card_html(doc["topic"], md)
    assert "하위 호환 테스트" in md
    assert "<!DOCTYPE html>" in html_out
