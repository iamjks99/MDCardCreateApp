# MDCardCreateApp 배포 전 점검 체크리스트 (DEPLOY_CHECKLIST)

- **시스템명:** 카드(MD) 생성 시스템 (`MDCardCreateApp`)
- **대상 단계:** `P06_DEPLOY` (Phase 1 ~ Phase 3 개발 및 자체 검증 완료, 로컬 배포 기동 상태)
- **로컬 실행 주소:** `http://127.0.0.1:8088/` (Swagger: `http://127.0.0.1:8088/docs`, Health: `http://127.0.0.1:8088/health`)
- **검증 환경:** Windows / `.venv/Scripts/python.exe` (`Python 3.14.4`)

---

## 1. 배포 전 점검 체크리스트

| 영역 | 점검 항목 | 점검 결과 | 확인 근거 |
| :--- | :--- | :---: | :--- |
| **환경·설정** | `.env` 환경변수 분리 및 `.env.example` 최신화 (`DB_MODE`, `OUTPUT_DIR`, `GENERATOR_MODE`) | **PASS** | `backend/core/config.py`, `.env.example` |
| **Git·보안** | `.env`, `.venv/`, `outputs/`, `logs/`, `*.db`, `*.recovered` Git 제외 및 민감 정보 미노출 | **PASS** | `.gitignore`, `config.to_safe_dict()` 마스킹, 테스트 검증 |
| **의존성** | `requirements.txt` 패키지 정합성 (`fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `pytest`, `httpx`) | **PASS** | `.venv` 설치 및 `pytest tests -q` 통과 |
| **DB·폴백** | SQLite `md_projects_json`(`project_id` PK + `(user_id, topic)` 유니크 키) 및 PostgreSQL(`JSONB`)/MySQL(`JSON`) 호환 스키마 | **PASS** | `backend/core/db_core.py`, `sql/schema_json_compat.sql` |
| **장애 복구** | 파일 쓰기 오류 `.recovered` 폴백, DB 오류 `fallback_db/*.json` 폴백, `outputs/execution.log` 기록 | **PASS** | `backend/core/file_core.py`, `db_core.py`, 테스트 검증 |
| **안전 설치 4원칙** | ① 폴더 생성 전 `y/n` 문의 ② 기존 설치 `SKIP` ③ 항목별 `y/n/q` 확인 ④ `logs/install_*.log` 기록 | **PASS** | `scripts/install_env.sh` 및 생성 번들 내 `scripts/install_env.sh` |
| **도메인·No Stubs** | `Domain Pack` 4종(+`general` 폴백), 3계층 병합(`REPLACE`/`APPEND`), 19개 산출물 및 6개 표준 섹션 | **PASS** | `tests/test_domain_phase1.py` |
| **승인 게이트·API** | API 5종, 미승인 건너뛰기 `409` 차단, 반려 사유 필수 `400`, `PROGRESS.md` 자동 갱신, ZIP 내보내기 | **PASS** | `tests/test_api_phase2.py` |
| **웹 UI·CORS·E2E** | CORS 헤더, 정적 웹 서빙(`/`), 브라우저 E2E 7단계(생성→열람→건너뛰기 차단→승인→반려→재승인→ZIP) | **PASS** | `tests/test_web_phase3.py`, 브라우저 E2E (콘솔 오류 0건) |

---

## 2. 로컬 기동 및 검증 절차 (Port 8088)

### PowerShell 기동
```powershell
cd C:\MyProjectsAI\MDCardCreateApp
if (Test-Path .\.venv\Scripts\Activate.ps1) { .\.venv\Scripts\Activate.ps1 }
$env:PYTHONPATH = "."
python -m uvicorn backend.api.main:app --reload --host 127.0.0.1 --port 8088
```

### 기동 후 확인 포인트
1. `http://127.0.0.1:8088/health` → `status: "ok"` 및 민감 정보 마스킹 확인
2. `http://127.0.0.1:8088/` → 상단 `API 정상 (sqlite / template)` 배지, 도메인 4종 및 대표 샘플 3종 로드 확인
3. `http://127.0.0.1:8088/docs` → REST API 5종 및 메타 엔드포인트 스펙 확인
4. 전체 회귀 테스트: `$env:PYTHONPATH = "."; python -m pytest tests -q` → 실패 0건 (`38 passed`)

---

## 3. 장애 대응 및 롤백 계획 (Rollback Runbook)

1. **애플리케이션 코드 롤백 (Git 소단위 커밋 기준):**
   - Phase 1 기준선 복원: `git checkout b7a0507` (또는 `git revert <commit_hash>`)
   - Phase 2 기준선 복원: `git checkout 20b8d4c`
2. **로컬 DB 및 산출물 복구:**
   - SQLite DB(`outputs/md_cards_local.db`) 손상 시 최근 백업 복사본 또는 `outputs/fallback_db/*.json` 폴백 파일에서 프로젝트 JSON을 복구한다.
   - 파일 I/O 오류 발생 시 `outputs/projects/<project_id>/*.recovered` 파일과 `outputs/execution.log`를 확인해 복원한다.
3. **포트 충돌 대응:**
   - 8088 포트 사용 중 오류 시 `--port <대체포트>`로 기동하거나 기존 프로세스를 종료한 뒤 재기동한다.

---

## 4. 배포 반영 결과 및 사후 모니터링 항목

- **반영 상태:** 로컬 배포 서버(`http://127.0.0.1:8088`) 기동 완료 — 사용자 최종 실사용 검증 대기 중.
- **사후 모니터링 항목:**
  - `outputs/execution.log` 내 `[ERROR]` / `[WARN]` 발생 추이 (미등록 도메인 폴백, I/O 폴백 여부)
  - `outputs/fallback_db/` 및 `*.recovered` 파일 생성 여부
  - 추후 확장(2차): PostgreSQL(`JSONB`)·MySQL(`JSON`) 운영 DB 전환, `LLMContentGenerator` 외부 API 연동, Flutter 모바일 클라이언트 연결
