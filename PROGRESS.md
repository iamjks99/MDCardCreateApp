# 진행 상태 (PROGRESS)

- **프로젝트:** 카드(MD) 생성 시스템 (`MDCardCreateApp`)
- **현재 위치:** `Phase 3`·`P06_DEPLOY` 완료 + 카드 체계 `v5.1` 보완 및 GitHub 원격(`Private`, `master`) 최초 푸시 완료 / 사용자 검증 대기
- **직전 단계 승인 여부:** `Phase 1`·`Phase 2` 승인 완료 / `Phase 3` + `P06_DEPLOY` + `v5.1` 카드 보완 자체 검증(`rtk pytest` 38 passed) 완료
- **현재 읽을 파일:** `AGENTS.md`, `PROGRESS.md`, `SKILL.md`
- **다음 단계 카드:** 사용자 `v5.1` 카드 검토·앱 실사용 검증 후 `generator.py` `v5.1` 동기화 또는 2차 확장(PostgreSQL·LLM·Flutter) 착수

## 핵심 결정 요약 (최대 3줄)
1. Phase 3·`P06_DEPLOY` 웹 UI E2E(`pytest` 38 passed, 브라우저 7단계 PASS)와 `DEPLOY_CHECKLIST.md`/`.html`·기동/중지 스크립트(`8088`) 구성을 완료했다.
2. `AGENTS.md`, `SKILL.md`, `workflow/01~06`, `.gitignore`를 `v5.1`(RTK·Graft 3대 토큰 최적화, 역할 분업, `P03` 재승인 복귀, 보안 4수칙)로 보완·백업(`outputs/backups/cards_v5_20261222`)하고 `rtk pytest`(38 passed)를 통과했다.
3. GitHub Private 저장소(`iamjks99/MDCardCreateApp`, `master`) 원격 연결 및 최초 푸시(`4f2d5d7`)를 완료했다.

## 다음 액션
- 사용자가 `v5.1` 카드 검토 및 로컬 앱(`./scripts/start_server.sh` → `http://127.0.0.1:8088/`) 실사용 검증 후, 개선·템플릿 동기화 또는 2차 확장 지시를 주면 반영한다.
