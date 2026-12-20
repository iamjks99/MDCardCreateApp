# MDCardCreateApp 단계별 실행 가이드 (1~6단계)

- **기준 환경:** Windows + Git Bash / Python 3.14.4 (`/c/Users/iamch/AppData/Local/Python/bin/python`)
- **기준 경로:** `C:\MyProjectsAI\MDCardCreateApp` (Git Bash: `/c/MyProjectsAI/MDCardCreateApp`)
- **진행 원칙:** 각 단계의 **[점검]**이 통과한 경우에만 다음 단계로 넘어갑니다. (PostgreSQL, Flutter는 현재 로컬 테스트 단계에서 미설치 상태로 건너뜁니다.)

---

## 한눈에 보기 (1~6단계 흐름)

| 단계 | 목적 | 핵심 점검 항목 | 통과 기준 |
| :--- | :--- | :--- | :--- |
| **1단계** | 프로젝트 폴더 점검 | `backend`, `scripts`, `tests`, `requirements.txt` 존재 여부 | 필수 폴더·파일 모두 확인 |
| **2단계** | Python 및 `.env` 점검 | 실제 `python.exe` 실행 가능 여부, `.env` 파일 존재 | `Python 3.14.4` 출력 및 `.env` 준비 |
| **3단계** | 가상환경(`.venv`) 점검·활성화 | `.venv/Scripts/activate` 존재 여부 확인 후 생성/활성화 | 프롬프트 앞에 `(.venv)` 표시 |
| **4단계** | 패키지 점검·단위 테스트 | `pytest`, `fastapi`, `uvicorn` 설치 여부 확인 후 테스트 | `pytest` 오류 0건 (`1 passed`) |
| **5단계** | 3개 주제 배치 실행·검증 | 비동기 실행, SQLite DB 저장, MD/HTML·로그 생성 | `outputs/` 내 DB·로그·주제 3건 생성 |
| **6단계** | FastAPI 서버 기동 (선택) | `uvicorn` 실행 및 `/health`, `/docs` 응답 확인 | `{"status":"ok",...}` 응답 확인 |

---

## 1단계: 프로젝트 폴더 및 파일 구조 점검

### 실행 명령 (Git Bash)
```bash
cd /c/MyProjectsAI/MDCardCreateApp
pwd
ls -la
```

### 통과 기준
- `backend`, `frontend`, `scripts`, `sql`, `tests`, `requirements.txt`, `.env.example`가 목록에 보이면 **2단계**로 진행합니다.

### 실패 시 조치
- 만약 `MDCardCreateApp` 폴더가 한 번 더 중첩되어 보인다면 아래 명령으로 안쪽 폴더로 이동한 뒤 다시 확인하세요.
```bash
cd /c/MyProjectsAI/MDCardCreateApp/MDCardCreateApp
ls -la
```

---

## 2단계: 실제 Python 경로 및 `.env` 점검

WindowsApps 별칭 충돌을 피하기 위해 확인된 실제 Python 경로를 변수(`PY`)에 지정해 점검합니다.

### 실행 명령 (Git Bash)
```bash
PY="/c/Users/iamch/AppData/Local/Python/bin/python"
test -x "$PY" && "$PY" --version || echo "[실패] Python 경로 확인 필요"
test -f .env && echo "[OK] .env 존재" || (cp .env.example .env && echo "[생성 완료] .env 복사됨")
```

### 통과 기준
- `Python 3.14.4`가 출력되고 `[OK] .env 존재` 또는 `[생성 완료] .env 복사됨`이 나오면 **3단계**로 진행합니다.

### 실패 시 조치
- `[실패] Python 경로 확인 필요`가 출력되면 `py -0`로 설치 경로를 재확인하세요.

---

## 3단계: 가상환경(`.venv`) 점검 후 생성·활성화

`.venv`가 이미 있으면 바로 활성화하고, 없을 때만 새로 생성합니다.

### 실행 명령 (Git Bash)
```bash
if [ -f ".venv/Scripts/activate" ]; then
  echo "[OK] 기존 .venv 발견 -> 활성화합니다."
  source .venv/Scripts/activate
else
  echo "[안내] .venv 없음 -> 새로 생성 후 활성화합니다."
  "$PY" -m venv .venv && source .venv/Scripts/activate
fi
which python
python --version
```

### 통과 기준
- 터미널 프롬프트 앞에 `(.venv)`가 붙고, `which python` 결과에 `.venv/Scripts/python`이 포함되면 **4단계**로 진행합니다.

### 실패 시 조치
- `source .venv/Scripts/activate`가 실패하면 `.venv` 폴더를 삭제(`rm -rf .venv`)한 뒤 3단계를 다시 실행하세요.

---

## 4단계: 필수 라이브러리 점검 및 단위 테스트(`pytest`)

가상환경 안에 `pytest`, `fastapi`, `uvicorn`이 설치되어 있는지 먼저 확인하고, 누락된 경우에만 `requirements.txt`를 설치한 뒤 테스트를 실행합니다.

### 실행 명령 (Git Bash)
```bash
python -m pip show pytest fastapi uvicorn >/dev/null 2>&1 || (python -m pip install --upgrade pip && python -m pip install -r requirements.txt)
PYTHONPATH=. python -m pytest -q
```

### 통과 기준
- `1 passed`가 출력되면 **5단계**로 진행합니다.

### 실패 시 조치
- `pip install` 중 네트워크 또는 빌드 오류가 나면 오류 메시지 마지막 5줄을 복사해 공유해 주세요.

---

## 5단계: 3개 주제 배치 실행 및 산출물·로그 확인

로컬 SQLite JSON 저장, `REPLACE`/`APPEND` 병합, 3개 주제 `.md`/`.html` 파일 및 `execution.log` 생성을 검증합니다.

### 실행 명령 (Git Bash)
```bash
PYTHONPATH=. python -m backend.api.card_service
ls -la outputs
ls -la outputs/TOPIC_*
cat outputs/execution.log
```

### 통과 기준
- `outputs/md_cards_local.db`, `outputs/execution.log`가 존재하고,
- `TOPIC_01_ECON_PUSH`, `TOPIC_02_WORKFLOW_GEN`, `TOPIC_03_EQUIPMENT_AI` 각 폴더에 `.md`와 `.html` 파일이 생성되었으면 **6단계**로 진행합니다.

---

## 6단계: FastAPI 백엔드 서버 기동 및 확인 (선택)

### 실행 명령 (Git Bash)
```bash
PYTHONPATH=. python -m uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 동작 확인 (브라우저 또는 새 Git Bash 창)
- **헬스 체크:** 브라우저에서 `http://localhost:8000/health` 접속 → `{"status":"ok", ...}` 확인
- **API 테스트 화면(Swagger):** 브라우저에서 `http://localhost:8000/docs` 접속 → `/cards/generate`, `/cards/batch` 직접 실행 테스트
- **서버 종료:** 실행 중인 Git Bash 창에서 `Ctrl + C`
