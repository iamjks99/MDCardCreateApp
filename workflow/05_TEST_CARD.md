# 단계 카드 P05: 테스트 (TEST)

## 역할
검증자(QA/Tester) 및 독립 리뷰어(`Reviewer`) 관점으로 **SW공학 4대 기본 테스트 기법**과 독립 코드 리뷰를 적용해 기능 정확성, 상태 전이 통제, 병합 규칙, 예외 복구, 동시성 및 E2E 흐름을 검증한다.

## 입력 (읽을 파일)
- `AGENTS.md`
- `PROGRESS.md`
- `BUILD_LOG.md` (또는 직전 구현 요약)
- `SKILL.md` (테스트 실행 절차)
- `workflow/06_DEPLOY_CARD.md` (Phase 3 완료 시 범위 확인용)

## 해야 할 일
1. **동등 분할 (Equivalence Partitioning, EP):**
   - 유효 파티션: 등록 도메인(`web_app`, `data_ai`, `workflow_automation`, `general`), 정상 `REPLACE`/`APPEND`, 스택 고정 재사용 입력
   - 무효 파티션: 빈 주제, 미등록 도메인(`general` 폴백 확인), 잘못된 단계 코드
2. **경계값 분석 (Boundary Value Analysis, BVA):**
   - 빈 문자열 / 1자 / 장문 입력, 추가 테스트 케이스 0건 / 1건 / 다건, 중복 항목 반복 입력, `P01`(최초) 및 `P06`(최종) 경계 전이
3. **상태 전이 및 결정 테이블 (State Transition & Decision Table Testing):**
   - 상태 전이: `P00_INIT` → `P01_PLAN` → ... → `P06_DEPLOY` 순차 승인, 미승인 단계 건너뛰기 차단, 반려(`REJECTED`) 후 재승인 전이, 승인 시 `PROGRESS.md` 포인터 갱신
   - 결정 테이블: (`Domain Pack` 유무 × `REPLACE` 값 유무 × `APPEND` 중복 여부) 조합별 최종 출력·변경 이력·경고 로그 검증
4. **오류 추정 (Error Guessing):**
   - 동일 `(user_id, topic)` 동시 요청 쓰기 충돌, 파일 쓰기 실패 폴백(`.recovered`), DB 오류 복구, CORS 차단, 생성 산출물 내 스텁(누락 섹션) 여부 점검
5. `PYTHONPATH=. rtk pytest tests -q`(폴백: `python -m pytest tests -q`, 실패 시 `rtk err`) 실행 및 (Phase 3) 브라우저 E2E 시나리오와 독립 코드 리뷰(엣지 케이스·논리 허점·보안·모범 사례)를 직접 수행하고, 필요 시 `rtk gain`으로 토큰 절감 현황을 점검한다.
6. 리뷰·테스트 중 설계 변경이 필요한 결함이 발견되면 임의 패치하지 않고 `P03_DESIGN`으로 복귀해 재승인을 요청한다.

## 하지 말아야 할 일
- 테스트 실패를 무시하거나 Assertion을 임의로 약화시켜 통과 처리하지 않는다.
- 실제 실행 없이 "통과할 것"이라고 추측해 보고하지 않는다.
- 테스트 승인 없이 다음 Phase 또는 `P06_DEPLOY`로 넘어가지 않는다.

## 산출물 (`TEST_REPORT.md` / `TEST_REPORT.html`)
1. 테스트 환경 및 실행 명령어
2. SW공학 4대 기법별 테스트 케이스 표 및 Pass/Fail 결과
3. E2E 검증 결과 및 장애 폴백 로그 확인 내역
4. 잔여 결함 및 검토·승인 요청 사항

## 완료 및 승인 기준 (Verification)
- 기존 테스트 및 신규 SW공학 4대 기법 테스트 전 항목 Pass(실패 0건).
- 사용자 승인 후 `PROGRESS.md`를 다음 Phase 또는 `06_DEPLOY`로 갱신한다.
