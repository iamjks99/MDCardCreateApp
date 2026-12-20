import asyncio
import io
from pathlib import Path
import uuid
import zipfile

from fastapi.testclient import TestClient

from backend.api.main import create_app
from backend.api.project_service import ProjectService
from backend.core.config import AppSettings, load_settings
from backend.domain.domain_packs import PRESET_SAMPLES


def _make_test_client(tmp_path: Path) -> tuple[TestClient, AppSettings]:
    settings = AppSettings(
        app_env="test",
        db_mode="sqlite",
        output_dir=tmp_path / "out",
        sqlite_path=tmp_path / "out" / "test_projects.db",
        generator_mode="template",
        postgres_dsn="postgresql://postgres:SUPER_SECRET_PG_PASS@localhost:5432/mdcards",
        mysql_dsn="mysql://root:SUPER_SECRET_MYSQL_PASS@localhost:3306/mdcards",
        llm_api_key="sk-test-SUPER_SECRET_API_KEY_9999",
    )
    app = create_app(settings)
    return TestClient(app), settings


# ---------------------------------------------------------------------------
# 1. 동등 분할 (Equivalence Partitioning, EP)
# ---------------------------------------------------------------------------


def test_ep_env_loader_and_secret_masking(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env.test"
    env_file.write_text(
        "APP_ENV=staging\n"
        "DB_MODE=sqlite\n"
        f"OUTPUT_DIR={tmp_path / 'env_out'}\n"
        "GENERATOR_MODE=template\n"
        "POSTGRES_DSN=postgresql://admin:TopSecret123@db.local:5432/app\n"
        "LLM_API_KEY=AIzaSySecretKeyTestValue\n",
        encoding="utf-8",
    )
    for key in ("APP_ENV", "DB_MODE", "DB_BACKEND", "OUTPUT_DIR", "SQLITE_PATH", "GENERATOR_MODE", "POSTGRES_DSN", "LLM_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    loaded = load_settings(env_file=env_file)
    safe = loaded.to_safe_dict()

    assert loaded.app_env == "staging"
    assert loaded.db_mode == "sqlite"
    assert loaded.generator_mode == "template"
    assert "TopSecret123" not in safe["postgres_dsn"]
    assert "***" in safe["postgres_dsn"]
    assert safe["llm_api_key"] == "***MASKED***"
    assert "AIzaSySecretKeyTestValue" not in str(safe)


def test_ep_create_list_get_domains_presets_and_invalid_inputs(tmp_path: Path):
    client, _ = _make_test_client(tmp_path)

    # 메타 엔드포인트 정상 동작
    domains_res = client.get("/api/domains")
    assert domains_res.status_code == 200
    assert len(domains_res.json()["domains"]) == 4

    presets_res = client.get("/api/presets")
    assert presets_res.status_code == 200
    assert len(presets_res.json()["presets"]) == 3

    # 유효 파티션: 정상 생성
    create_res = client.post("/api/projects", json=PRESET_SAMPLES[0])
    assert create_res.status_code == 201
    body = create_res.json()
    project_id = body["project_id"]
    uuid.UUID(project_id)  # UUID4 형식 검증
    assert body["document_count"] == 19
    assert body["project"]["current_stage"] == "P01_PLAN"
    assert body["project"]["version"] == 1

    # 목록 및 단건 조회
    list_res = client.get("/api/projects", params={"user_id": "user_01"})
    assert list_res.status_code == 200
    assert list_res.json()["count"] == 1
    assert list_res.json()["projects"][0]["project_id"] == project_id

    get_res = client.get(f"/api/projects/{project_id}")
    assert get_res.status_code == 200
    assert get_res.json()["project_id"] == project_id
    assert len(get_res.json()["documents"]) == 19

    # 무효 파티션: 빈 주제(400), 미존재 project_id(404), 잘못된 stage_code(400)
    bad_topic = client.post("/api/projects", json={"user_id": "u1", "topic": "   ", "domain": "web_app"})
    assert bad_topic.status_code == 400

    missing_res = client.get("/api/projects/non-existent-project-id")
    assert missing_res.status_code == 404

    bad_stage = client.post(f"/api/projects/{project_id}/stages/P99_INVALID/approve")
    assert bad_stage.status_code == 400


# ---------------------------------------------------------------------------
# 2. 경계값 분석 (Boundary Value Analysis, BVA)
# ---------------------------------------------------------------------------


def test_bva_upsert_version_increment_and_boundary_stages(tmp_path: Path):
    client, _ = _make_test_client(tmp_path)

    payload = {
        "code": "BVA_PROJ",
        "user_id": "bva_user",
        "domain": "general",
        "topic": "버전 업서트 경계 테스트",
    }
    res1 = client.post("/api/projects", json=payload)
    assert res1.status_code == 201
    pid1 = res1.json()["project_id"]
    assert res1.json()["project"]["version"] == 1

    # 동일 (user_id, topic) 재요청 -> 동일 project_id 유지, version 2 증가
    payload2 = {**payload, "purpose": "수정된 목적 반영"}
    res2 = client.post("/api/projects", json=payload2)
    assert res2.status_code == 201
    assert res2.json()["project_id"] == pid1
    assert res2.json()["project"]["version"] == 2

    # P00_INIT 직접 승인 시도 차단 (400)
    p00_res = client.post(f"/api/projects/{pid1}/stages/P00_INIT/approve")
    assert p00_res.status_code == 400

    # 빈 반려 사유 차단 (400)
    empty_reject = client.post(
        f"/api/projects/{pid1}/stages/P01_PLAN/reject",
        json={"reason": "   "},
    )
    assert empty_reject.status_code == 400


# ---------------------------------------------------------------------------
# 3. 상태 전이 및 결정 테이블 (State Transition & Decision Table Testing)
# ---------------------------------------------------------------------------


def test_state_transition_skip_block_reject_reapprove_full_flow_and_zip(tmp_path: Path):
    client, settings = _make_test_client(tmp_path)

    create_res = client.post(
        "/api/projects",
        json={
            "code": "FLOW_E2E",
            "user_id": "flow_user",
            "domain": "workflow_automation",
            "topic": "승인 게이트 전체 흐름 검증",
        },
    )
    assert create_res.status_code == 201
    pid = create_res.json()["project_id"]

    # 미승인 상태에서 P02_ANALYSIS 건너뛰기 승인 차단 (409)
    skip_res = client.post(f"/api/projects/{pid}/stages/P02_ANALYSIS/approve")
    assert skip_res.status_code == 409

    # P01_PLAN 반려 -> 상태 REJECTED, 반려 사유 및 PROGRESS.md 자동 반영
    rej_res = client.post(
        f"/api/projects/{pid}/stages/P01_PLAN/reject",
        json={"reason": "MVP 경계 보완 필요", "reviewer": "lead"},
    )
    assert rej_res.status_code == 200
    rej_proj = rej_res.json()["project"]
    assert rej_proj["stage_states"]["P01_PLAN"]["status"] == "REJECTED"
    assert rej_proj["stage_states"]["P01_PLAN"]["rejected_reason"] == "MVP 경계 보완 필요"
    assert "MVP 경계 보완 필요" in rej_proj["documents"]["PROGRESS.md"]["content"]

    # 반려 상태에서 여전히 P02 건너뛰기 차단 (409)
    skip_after_rej = client.post(f"/api/projects/{pid}/stages/P02_ANALYSIS/approve")
    assert skip_after_rej.status_code == 409

    # P01_PLAN 재승인 -> APPROVED, P02_ANALYSIS IN_PROGRESS 해제
    reapprove_res = client.post(
        f"/api/projects/{pid}/stages/P01_PLAN/approve",
        json={"approver": "lead"},
    )
    assert reapprove_res.status_code == 200
    p1_done = reapprove_res.json()["project"]
    assert p1_done["stage_states"]["P01_PLAN"]["status"] == "APPROVED"
    assert p1_done["stage_states"]["P01_PLAN"]["rejected_reason"] is None
    assert p1_done["stage_states"]["P02_ANALYSIS"]["status"] == "IN_PROGRESS"
    assert p1_done["current_stage"] == "P02_ANALYSIS"

    # 이미 승인된 P01 중복 승인 및 반려 모두 차단 (409)
    assert client.post(f"/api/projects/{pid}/stages/P01_PLAN/approve").status_code == 409
    assert client.post(f"/api/projects/{pid}/stages/P01_PLAN/reject", json={"reason": "불가"}).status_code == 409

    # P02 ~ P06 순차 승인 완료
    for stage in ("P02_ANALYSIS", "P03_DESIGN", "P04_BUILD", "P05_TEST", "P06_DEPLOY"):
        res = client.post(f"/api/projects/{pid}/stages/{stage}/approve")
        assert res.status_code == 200

    final_proj = client.get(f"/api/projects/{pid}").json()
    assert final_proj["completed"] is True
    assert final_proj["current_stage"] == "P06_DEPLOY"
    assert final_proj["stage_states"]["P06_DEPLOY"]["status"] == "APPROVED"
    assert "전체 6단계 파이프라인 종료" in final_proj["documents"]["PROGRESS.md"]["content"]

    # 디스크 PROGRESS.md에도 최신 상태 동기화 확인
    disk_progress = (settings.output_dir / "projects" / pid / "PROGRESS.md").read_text(encoding="utf-8")
    assert "전체 6단계 파이프라인 종료" in disk_progress

    # ZIP 내보내기 무결성 검증 (19개 파일 + 최신 PROGRESS.md 반영)
    zip_res = client.get(f"/api/projects/{pid}/export")
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"
    assert "attachment; filename=" in zip_res.headers["content-disposition"]

    with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
        names = set(zf.namelist())
        assert len(names) == 19
        assert "AGENTS.md" in names
        assert "PROGRESS.md" in names
        assert "SKILL.md" in names
        assert "workflow/05_TEST_CARD.md" in names
        assert "scripts/install_env.sh" in names
        zip_progress = zf.read("PROGRESS.md").decode("utf-8")
        assert "전체 6단계 파이프라인 종료" in zip_progress


# ---------------------------------------------------------------------------
# 4. 오류 추정 (Error Guessing): 동시성·사용자 격리·민감 정보 미노출·DB 폴백
# ---------------------------------------------------------------------------


def test_error_guessing_multi_user_isolation_and_concurrent_writes(tmp_path: Path):
    client, settings = _make_test_client(tmp_path)

    # 서로 다른 사용자가 동일 주제로 생성 시 완전 격리 (각기 다른 project_id)
    r_a = client.post("/api/projects", json={"user_id": "user_a", "topic": "공통 주제", "domain": "web_app"})
    r_b = client.post("/api/projects", json={"user_id": "user_b", "topic": "공통 주제", "domain": "data_ai"})
    assert r_a.status_code == 201 and r_b.status_code == 201
    assert r_a.json()["project_id"] != r_b.json()["project_id"]

    list_a = client.get("/api/projects", params={"user_id": "user_a"}).json()
    list_b = client.get("/api/projects", params={"user_id": "user_b"}).json()
    assert list_a["count"] == 1 and list_a["projects"][0]["domain"] == "web_app"
    assert list_b["count"] == 1 and list_b["projects"][0]["domain"] == "data_ai"

    # 동일 (user_id, topic) 동시 비동기 업서트 직렬화 검증 (충돌 0건, 최종 version == 5)
    service = ProjectService(settings)

    async def _run_concurrent():
        tasks = [
            service.create_or_update_project(
                {"user_id": "concurrent_user", "topic": "동시성 테스트 주제", "domain": "general"}
            )
            for _ in range(5)
        ]
        return await asyncio.gather(*tasks)

    results = asyncio.run(_run_concurrent())
    project_ids = {r["project_id"] for r in results}
    versions = sorted(r["project"]["version"] for r in results)
    assert len(project_ids) == 1
    assert versions == [1, 2, 3, 4, 5]


def test_error_guessing_no_secret_leak_and_db_fallback(tmp_path: Path):
    client, settings = _make_test_client(tmp_path)

    health_res = client.get("/health")
    assert health_res.status_code == 200
    health_text = health_res.text
    for secret in ("SUPER_SECRET_PG_PASS", "SUPER_SECRET_MYSQL_PASS", "SUPER_SECRET_API_KEY_9999"):
        assert secret not in health_text

    # 프로젝트 생성 후 실행 로그에도 민감 정보 미노출 확인
    client.post("/api/projects", json={"user_id": "sec_user", "topic": "보안 로그 점검", "domain": "general"})
    log_text = (settings.output_dir / "execution.log").read_text(encoding="utf-8")
    for secret in ("SUPER_SECRET_PG_PASS", "SUPER_SECRET_MYSQL_PASS", "SUPER_SECRET_API_KEY_9999"):
        assert secret not in log_text

    # DB 저장 오류 시 폴백 JSON 생성 검증
    service = ProjectService(settings)
    ok, meta = asyncio.run(
        service.db.upsert_project(
            {"user_id": "fb_user", "topic": "DB 폴백 검증", "domain": "general"},
            simulate_error=True,
        )
    )
    assert ok is False
    assert Path(meta["fallback_file"]).exists()
