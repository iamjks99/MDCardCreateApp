# 진행 상태 (PROGRESS)

- **프로젝트:** 카드(MD) 생성 시스템 (`MDCardCreateApp`)
- **현재 위치:** `Phase 3` 및 `P06_DEPLOY` 로컬 배포 완료 (`http://127.0.0.1:8088/` 기동 중) / 사용자 최종 실사용 검증 대기
- **직전 단계 승인 여부:** `Phase 1`·`Phase 2` 승인 완료 / `Phase 3` + `P06_DEPLOY` 자체 검증(`pytest` 38 passed + 브라우저 E2E 7단계 PASS) 완료
- **현재 읽을 파일:** `AGENTS.md`, `PROGRESS.md`, `DEPLOY_CHECKLIST.md`
- **다음 단계 카드:** 사용자 최종 실사용 검증 피드백 반영 또는 2차 확장(PostgreSQL·LLM 연동·Flutter) 착수

## 핵심 결정 요약 (최대 3줄)
1. Phase 3에서 FastAPI CORS·정적 웹 서빙(`main.py`)과 실동작 웹 UI(`frontend/web/index.html`, `styles.css`, `app.js`)를 연결해 생성·미리보기·승인/반려·ZIP 다운로드 E2E를 완성했다.
2. 로컬 서버를 `http://127.0.0.1:8088/`로 기동해 `pytest tests -q`(38 passed) 및 브라우저 E2E 7단계(콘솔 오류 0건, 47,110 bytes ZIP 다운로드)를 전 항목 자체 검증 통과했다.
3. `06_DEPLOY` 체크리스트(`DEPLOY_CHECKLIST.md`/`.html`) 작성 및 `SKILL.md` 8088 포트 반영을 마치고 최종 커밋을 완료했다.

## 다음 액션
- 사용자가 `http://127.0.0.1:8088/`에서 직접 최종 사용·검증한 뒤, 개선 요청이나 2차 확장 지시를 주면 반영한다.
