# 진행 상태 (PROGRESS)

- **프로젝트:** 카드(MD) 생성 시스템 (`MDCardCreateApp`)
- **현재 위치:** `Phase 2` 착수 (`02_ANALYSIS` → `03_DESIGN` Phase 2 구현 계획 승인 대기)
- **직전 단계 승인 여부:** `Phase 1` 완료 및 사용자 승인 확인 (`pytest tests -q` 30 passed) / `Phase 2` 계획 승인 대기 중
- **현재 읽을 파일:** `AGENTS.md`, `PROGRESS.md`, `HANDOFF.md`(Phase 2 섹션), `workflow/03_DESIGN_CARD.md`
- **다음 단계 카드:** `workflow/04_BUILD_CARD.md` (Phase 2 구현 계획 승인 후 진행)

## 핵심 결정 요약 (최대 3줄)
1. Phase 1 도메인 엔진(`models.py`, `domain_packs.py`, `merge_engine.py`, `generator.py`, `card_business.py`)과 SW공학 4대 테스트(`30 passed`)가 승인 완료되었다.
2. Git 저장소 초기화 및 `.gitignore`(`.env`, `.venv/`, `outputs/`, `logs/` 제외)를 적용해 Phase 1 소단위 커밋 기준선을 확보했다.
3. Phase 2에서는 `.env` 로더, `project_id` PK + `(user_id, topic)` 유니크 DB 저장, 승인 게이트 상태 머신 및 REST API 5종(ZIP 내보내기 포함)을 구축한다.

## 다음 액션
- Phase 2 구현 계획(모듈·스키마·API 계약·SW공학 4대 기법 테스트 계획·확인 질문)에 대한 사용자 승인을 받은 뒤 `04_BUILD`를 시작한다.
