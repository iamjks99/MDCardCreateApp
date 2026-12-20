# MDCardCreateApp 프로젝트 인계 문서 (HANDOFF v5)

> **참조 수명 규칙:** 이 문서는 **최초 착수 시**와 **Phase 전환 시**에만 참조한다. 일상 소단위 구현 턴에서는 `AGENTS.md`, `PROGRESS.md`, 현재 단계 카드(`workflow/0X_*.md`)만 읽는다.
> - 핵심 개발 사상 및 상시 규칙: `AGENTS.md` 참조
> - 환경 점검·안전 설치 4대 원칙·테스트·커밋 절차: `SKILL.md` 참조

---

## 1. 개발 취지 및 최종 목표 (Why & What)
- **시스템명:** 카드(MD) 생성 시스템 (`MDCardCreateApp`) / **루트:** `C:\MyProjectsAI\MDCardCreateApp`
- **개발 취지 (Why):** 바이브 코딩 시 긴 대화창 의존으로 생기는 **토큰 낭비, 맥락 유실, 승인 없는 무단 구현, 요약 스텁(Stub) 양산** 문제를 해결하기 위해, 로컬 파일 기반 개발 규율(`AGENTS.md`, `PROGRESS.md`, `SKILL.md`, `workflow/01~06`)을 어떤 새 프로젝트 주제에도 즉시 복제·생성해 주는 범용 도구를 만든다.
- **최종 목표 (What):** 사용자가 웹(추후 모바일 앱)에서 **주제·목적/배경·도메인·가변 옵션**을 입력하면, 설계서 수준의 표준 문서 세트(`AGENTS.md`, `PROGRESS.md`, `SKILL.md`, `workflow/01_PLAN_CARD.md` ~ `06_DEPLOY_CARD.md` 및 각 `.html`)를 자동 생성하고, 단계별 **승인 게이트(승인/반려)**와 **ZIP 내보내기**를 관리하는 시스템 완성.

---

## 2. 로컬 실행 환경 (검증 완료)
- **OS / Shell:** Windows 10/11 (PowerShell 및 Git Bash 병행)
- **Python:** `3.14.4` (`C:\Users\iamch\AppData\Local\Python\bin\python.exe` — 반드시 프로젝트 `.venv` 활성화 후 실행, 명령은 `SKILL.md` 1절 참조)
- **설치 완료 패키지:** `pytest`, `fastapi`, `uvicorn` (`requirements.txt` 설치 완료)
- **로컬 DB:** SQLite (`outputs/md_cards_local.db`, PostgreSQL `JSONB` / MySQL 8.0+ `JSON` 호환 구조)
- **보류(미설치) 항목:** PostgreSQL, Flutter (Phase 1~3 완성 후 확장 단계에서 도입)

---

## 3. 현행 코드 상태 vs 최초 아키텍처 Gap 분석

현행 코드(`MDCardCreateApp_TechStack_v3`)는 실행 파이프라인 뼈대만 존재하며 핵심 비즈니스 기능이 누락되어 있다.

- **유지할 자산:** 계층 분리(`backend/core`, `domain`, `api`, `frontend/web`, `sql`, `tests`), 비동기 처리 및 장애 폴백(`.recovered` / JSON 백업 / `outputs/execution.log`), `pytest` 및 FastAPI 기동 기반.
- **복구해야 할 7대 누락 항목:**

| 번호 | 항목 | 현행 v3 상태 | 목표 아키텍처 요구사항 |
| :---: | :--- | :--- | :--- |
| **1** | **표준 카드 세트 (No Stubs)** | 주제당 10줄짜리 요약 파일 1장(`TOPIC_*.md/.html`) | `AGENTS.md`, `PROGRESS.md`, `SKILL.md`, `workflow/01~06` 카드 및 `.html`을 설계서 수준 디테일로 일괄 생성 |
| **2** | **3계층 병합 엔진** | `Domain Pack` 없음, `Base` 4줄 축소, 이력 미기록 | `Base`(불변) + `Domain Pack`(프리셋) + `User Input`(스택 고정 / `REPLACE` 이력 / `APPEND` 중복 제거) |
| **3** | **승인 게이트 & 상태 전이** | 1회 배치 실행 후 종료 | `P00`~`P06` 상태(`PENDING`/`IN_PROGRESS`/`APPROVED`/`REJECTED`) 관리, 미승인 우회 차단, `PROGRESS.md` 자동 갱신 |
| **4** | **SW공학 4대 테스트 (`P05`)** | 단순 문자열 리스트 추가 수준 | `05_TEST` 독립 단계 + **동등 분할, 경계값 분석, 상태 전이·결정 테이블, 오류 추정** 구조화 |
| **5** | **동적 주제 입력** | `TOPICS_3` 샘플 3건 하드코딩 | 웹 UI/API에서 임의 주제·배경·도메인 실시간 생성·조회·수정 (기존 3개 주제는 프리셋/샘플 전환) |
| **6** | **웹 UI 실동작 & CORS** | 단순 폼 1개, CORS/정적 서빙 미설정 | FastAPI CORS 허용 및 정적 서빙(`http://localhost:8000`), 생성→열람→승인/반려→ZIP 다운로드 E2E |
| **7** | **`.env` 설정 & 안전 스크립트** | `.env` 미로드 | 환경변수 로더 연동 + `SKILL.md` 안전 설치 4대 원칙 유지 및 생성 산출물 반영 |

---

## 4. 핵심 아키텍처 명세 (구현 기준)

### 4.1 표준 단계 코드 체계 (`P00` ~ `P06` 통일)
| 단계 코드 | 단계명 | 대응 카드 파일 | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| `P00_INIT` | 진행 전 | `PROGRESS.md` | 초기 입력 메타데이터 및 도메인 선택 |
| `P01_PLAN` | 1. 계획 | `workflow/01_PLAN_CARD.md` | `PLAN.md` / `.html` |
| `P02_ANALYSIS` | 2. 분석 | `workflow/02_ANALYSIS_CARD.md` | `ANALYSIS.md` / `.html` |
| `P03_DESIGN` | 3. 설계 | `workflow/03_DESIGN_CARD.md` | `DESIGN.md` / `.html` |
| `P04_BUILD` | 4. 구현 | `workflow/04_BUILD_CARD.md` | `BUILD_LOG.md` / `.html` |
| `P05_TEST` | 5. 테스트 | `workflow/05_TEST_CARD.md` | `TEST_REPORT.md` / `.html` |
| `P06_DEPLOY` | 6. 배포 | `workflow/06_DEPLOY_CARD.md` | `DEPLOY_CHECKLIST.md` / `.html` |

- 생성되는 각 단계 카드는 **역할 / 입력(읽을 파일) / 해야 할 일 / 하지 말아야 할 일 / 산출물 / 완료·승인 기준** 6개 표준 섹션을 설계서 수준으로 포함한다.

### 4.2 카드 생성 엔진 경계 (템플릿 MVP vs LLM 확장)
- **1차 MVP (필수):** 외부 API 키 없이 로컬에서 결정론적으로 즉시 동작하는 **`Domain Pack` 템플릿 + 3계층 병합 엔진**으로 구현.
- **확장 슬롯 (인터페이스 분리):** `backend/domain/generator.py`에 `ContentGenerator` 추상 인터페이스를 정의하고, `TemplateContentGenerator`(기본)와 `LLMContentGenerator`(향후 Gemini/OpenAI 연동용 슬롯)를 분리.

### 4.3 3계층 병합 규칙 및 대표 샘플 3종
1. **`Base Template` (불변):** 6단계 흐름, 이중 승인 게이트, 로컬 4단계 루프, No Stubs, 안전 설치 4원칙, SW공학 4대 테스트 프레임.
2. **`Domain Pack` (도메인 프리셋):** 최소 4종(`web_app`, `data_ai`, `workflow_automation`, `general`). 미등록 도메인 입력 시 `general`로 폴백 + `WARN` 로그.
3. **`User Input` (최우선 가변 입력):**
   - **스택 고정 재사용:** 주제·목적·배경만 입력하고 기술 스택 오버라이드를 비우면 `Domain Pack`의 검증된 스택을 유지한 채 카드 세트 생성.
   - **`REPLACE`:** 항목 교체 + `[변경 이력: 기존값 -> 신규값]` 기록 (빈 값 입력 시 기본값 유지 + `WARN` 로그).
   - **`APPEND`:** 기존 목록 하단 누적 + 중복 제거(Deduplication) 및 공백 무시.
- **대표 검증 샘플(프리셋 3종):**
  1. 경제 선행지수 웹·모바일 푸시 (`TOPIC_01_ECON_PUSH`, `web_app`)
  2. 워크플로우 도메인별 자동 작성 시스템 (`TOPIC_02_WORKFLOW_GEN`, `workflow_automation`)
  3. 장비 100대 불량 예측·상관성 분석 AI (`TOPIC_03_EQUIPMENT_AI`, `data_ai`)

### 4.4 DB 키 설계 및 동시성 기준 (확정)
- **식별 및 유니크 키:**
  - `project_id`: 시스템 내부 기본키(PK, UUID 또는 단조 증가 식별자 — API 경로 `/api/projects/{project_id}`에 사용)
  - `(user_id, topic)`: 사용자·주제 단위 격리 유니크 키 (동일 키 재요청 시 `version` 증가 업서트)
- **동시성 및 호환성:** `asyncio.Lock` 기반 동시 쓰기 직렬화 + 낙관적 `version` 관리 + PostgreSQL(`JSONB`)·MySQL 8.0+(`JSON`) 1:1 호환 JSON 문서 컬럼 구조 유지.

---

## 5. 오케스트레이션 2층위 구성 및 Phase ↔ Card 매핑 규칙

### 5.1 오케스트레이션 2층위 구분
| 층위 | 대상 | 권장 구성 및 운영 원칙 |
| :--- | :--- | :--- |
| **1층위: 앱 개발 시** (Antigravity 운영) | `MDCardCreateApp` 자체 개발 | **오케스트레이터 1 + 실행 3역할(총 4역할):** ① 메인 오케스트레이터(`PROGRESS.md`·계획·승인 통제) ② 분석/설계(*코드 수정 금지*) ③ 구현(*독립 모듈 Backend/Frontend에 한해 최대 2병렬*) ④ 검증/테스트. (6단계 에이전트 동시 실행 금지, 순차 분리 기본 + 독립 작업 최대 2~3병렬 상한) |
| **2층위: 생성 산출물** (앱이 출력할 카드) | 사용자가 생성한 타깃 프로젝트 | 생성되는 `AGENTS.md`와 `workflow/01~06` 카드 자체도 추후 다른 프로젝트에서 에이전트가 **6단계 순차 분리 실행·역할 경계 준수** 방식으로 동작하도록 구조화 |

### 5.2 Phase(1~3) ↔ workflow 카드(`01~06`) 적용 매핑 (혼선 방지)
- 이 프로젝트는 이미 전체 기획(`P01`)이 확정되어 `HANDOFF.md`로 인계된 상태이므로, **`PLAN.md`를 처음부터 다시 쓰지 않고 아래 미니 사이클로 Phase 1~3을 진행한다:**
  - **각 Phase(1, 2, 3) 내부 사이클:** `02_ANALYSIS`(현행 코드 스캔) → `03_DESIGN`(해당 Phase 구현 계획 요약 & 사용자 승인) → `04_BUILD`(소단위 구현 & 커밋) → `05_TEST`(SW공학 4대 기법 검증)
  - **최종 마무리 (Phase 3 완료 후):** `06_DEPLOY`(보안·안전 스크립트·롤백 점검 및 최종 릴리즈 승인)

---

## 6. 단계별 개발 로드맵 및 완료 기준 (DoD)

### Phase 1: 도메인 엔진 본체 복구 (`backend/domain/`)
- **범위:** `Domain Pack` 4종(+`general` 폴백), 3계층 병합 엔진(`REPLACE` 이력·`APPEND` 중복 제거·스택 고정 재사용), `ContentGenerator` 인터페이스 + `TemplateContentGenerator`, 표준 세트(`AGENTS.md`, `PROGRESS.md`, `SKILL.md`, `workflow/01~06` 및 `.html`) 생성, `05_TEST` SW공학 4대 기법 구조화.
- **DoD:** 기존 + 신규 SW공학 4대 기법 `pytest` 통과, 생성 카드 6개 표준 섹션·비-스텁 검증 통과, `PROGRESS.md` 갱신 및 커밋.

### Phase 2: 승인 게이트·상태 API 및 `.env` 연동 (`backend/core/`, `backend/api/`)
- **범위:** `.env` 로더(`DB_MODE`, `OUTPUT_DIR`, `GENERATOR_MODE`), `project_id` + `(user_id, topic)` 기반 DB 저장, API 5종:
  - `POST /api/projects` / `GET /api/projects` / `GET /api/projects/{project_id}`
  - `POST /api/projects/{project_id}/stages/{stage_code}/approve` (승인·다음 단계 해제·`PROGRESS.md` 자동 갱신)
  - `POST /api/projects/{project_id}/stages/{stage_code}/reject` (반려 사유 기록)
  - `GET /api/projects/{project_id}/export` (전체 `.md`/`.html` 세트 ZIP 다운로드)
- **DoD:** FastAPI `TestClient` 통합 테스트(생성 → 미승인 건너뛰기 차단 → 순차 승인 → 반려 후 재승인 → ZIP 내보내기 → 동시 사용자 격리) 통과, 민감 정보 로그 미노출, `PROGRESS.md` 갱신.

### Phase 3: 실동작 웹 UI 연결 (`frontend/web/`, `backend/api/main.py`)
- **범위:** FastAPI CORS 및 정적 웹 서빙(`http://localhost:8000`), 웹 UI(주제·목적/배경·도메인·3샘플 원클릭·`REPLACE`/`APPEND` 입력 폼, 프로젝트 목록 및 `P01~P06` 진행 바, `AGENTS.md`/`PROGRESS.md`/`SKILL.md`/단계 카드 MD·HTML 미리보기, 승인/반려·ZIP 다운로드 버튼).
- **DoD:** 브라우저 E2E(생성 → 열람 → `P01` 승인 → `P02` 해제 → 반려 후 재승인 → ZIP 다운로드) 통과, 전체 `pytest` 회귀 통과, `06_DEPLOY` 체크리스트 완료.

---

## 7. 에이전트 첫 실행 지시사항 (Start Here)
1. `AGENTS.md`, `PROGRESS.md`, `HANDOFF.md`, `SKILL.md`를 읽고 `C:\MyProjectsAI\MDCardCreateApp`의 실제 파일 트리와 `backend/`, `frontend/`, `tests/` 코드를 스캔하라.
2. **코드를 수정하지 말고**, 5.2절 매핑에 따라 **Phase 1 구현 계획(수정·추가 파일 목록, 설계 요약, SW공학 4대 기법 테스트 계획, 확인 필요 질문)**을 간결하게 요약해 제시한 뒤 `검토 해주세요.`로 마무리하라.
3. 사용자의 명시적 승인(`승인` / `진행`) 후 Phase 1 구현(`04_BUILD`)을 시작하라.
