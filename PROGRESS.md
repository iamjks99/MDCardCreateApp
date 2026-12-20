# 진행 상태 (PROGRESS)

- **프로젝트:** 카드(MD) 생성 시스템 (`MDCardCreateApp`)
- **현재 위치:** `Phase 2` 구현(`04_BUILD`) 및 테스트(`05_TEST`) 완료 / 사용자 검토·승인 대기 (`Phase 3` 전환 전)
- **직전 단계 승인 여부:** `Phase 1` 승인 완료 / `Phase 2` 승인 게이트·API 5종·`.env`·ZIP 내보내기 구현 및 `pytest tests -q`(36 passed) 완료, 검토 대기 중
- **현재 읽을 파일:** `AGENTS.md`, `PROGRESS.md`, `workflow/05_TEST_CARD.md`
- **다음 단계 카드:** `HANDOFF.md`(Phase 3 섹션) 및 `workflow/02_ANALYSIS_CARD.md` (Phase 2 승인 후 Phase 3 웹 UI 계획 수립)

## 핵심 결정 요약 (최대 3줄)
1. `.env` 로더(`config.py`, 민감 정보 마스킹)와 `project_id`(UUID4 PK) + `(user_id, topic)` 유니크 키 기반 `md_projects_json` 저장소(`db_core.py`) 및 SQL 호환 스키마를 구현했다.
2. `P00`~`P06` 승인 게이트 상태 머신(`stage_gate.py`: 미승인 건너뛰기 409 차단, 반려 사유 필수 기록, `PROGRESS.md`/`.html` 자동 동기화)과 REST API 5종·ZIP 내보내기(`project_service.py`, `main.py`)를 완성했다.
3. FastAPI `TestClient` 기반 SW공학 4대 테스트 기법 통합 테스트(`test_api_phase2.py`) 포함 `pytest tests -q` 36건 전량 통과를 검증했다.

## 다음 액션
- 사용자의 Phase 2 검토·승인을 받은 뒤, Phase 3(CORS·정적 서빙 및 실동작 웹 UI 연결 + 브라우저 E2E + `06_DEPLOY`) 구현 계획을 요약 제시한다.
