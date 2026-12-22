# SKILL.md — MDCardCreateApp 반복 작업 및 안전 실행 절차 (v5.1)

이 문서는 매 Phase·작업 단위마다 반복 실행하는 **환경 점검, 안전 설치 4대 원칙, 테스트, 서버 기동, Git 소단위 커밋, 세션 초기화**의 단일 기준 절차입니다.

---

## 1. 사전 환경 점검 및 `.venv` 활성화 (필수 선행, Git Bash 기본)
Windows 환경의 `WindowsApps` 별칭 충돌을 피하기 위해 모든 Python 명령 전에 `.venv` 활성화를 먼저 점검하고 통과 시에만 다음 단계를 실행한다. (명령 안내는 **Git Bash 기본**, PowerShell은 사용자 요청 시에만 사용)

### Git Bash (기본)
```bash
cd /c/MyProjectsAI/MDCardCreateApp
test -f .venv/Scripts/activate && source .venv/Scripts/activate || echo "[실패] .venv 확인 필요"
which python
python --version
```

- **Verification:** 실행 경로에 `.venv/Scripts/python`이 포함되고 `Python 3.14.4`가 출력되어야 한다.

---

## 2. 안전 설치 스크립트(`scripts/install_env.sh`) 4대 필수 원칙 (단일 원본)
설치 스크립트를 작성·수정하거나 우리 앱이 타깃 프로젝트용 `SKILL.md`·스크립트를 생성할 때 아래 4가지를 반드시 준수한다.

1. **폴더 생성 전 문의:** 대상 폴더가 없으면 자동 생성하지 않고 사용자에게 먼저 문의(`y/n`)한 뒤 승인 시에만 생성한다.
2. **기존 설치 확인:** 설치 전 명령어·버전 존재 여부를 확인하고, 이미 설치되어 있으면 건너뛴다(`SKIP`).
3. **단계별 확인:** 설치 항목이 여러 개일 때 항목마다 사용자에게 `y=설치 / n=건너뛰기 / q=종료`를 묻는다.
4. **설치 로그 기록:** 모든 점검·선택·설치 결과를 타임스탬프 로그(`logs/install_YYYYMMDD_HHMMSS.log`)에 기록한다.

---

## 3. 단위·통합 테스트 실행 (`pytest`)
- 임시 백업 폴더 충돌을 막기 위해 `tests` 경로를 명시하고, 향후 CLI 자동화 도구와도 호환되도록 간결한 표준 출력(`-q`)으로 실행한다.

### Git Bash (기본, `rtk` 설치 시 우선 래퍼 사용)
```bash
# RTK 설치 환경 (권장: 실패/요약 중심으로 출력 토큰 절감)
PYTHONPATH=. rtk pytest tests -q

# RTK 미설치 환경 (폴백)
PYTHONPATH=. python -m pytest tests -q
```

- **Verification:** 실패 0건(`passed`) 확인. 실패 시 원본 오류 메시지를 확인해 수정 후 재실행하며, 통과 전에는 완료 보고하지 않는다.

---

## 4. 로컬 FastAPI 서버 기동 및 확인
### 간편 시작 / 종료 스크립트 (Git Bash 기본, 포트 8088)
```bash
./scripts/start_server.sh
./scripts/stop_server.sh
# 다른 포트 지정 예시:
./scripts/start_server.sh 8090
./scripts/stop_server.sh 8090
```

### Git Bash (직접 실행)
```bash
PYTHONPATH=. python -m uvicorn backend.api.main:app --reload --host 127.0.0.1 --port 8088
```

- **Verification:** `http://127.0.0.1:8088/health` 정상 응답, `http://127.0.0.1:8088/docs` Swagger 확인, `http://127.0.0.1:8088/` 웹 UI E2E 확인.

---

## 5. 작업 단위 종료: 로컬 기록 갱신 및 Git 소단위 커밋
1기능 또는 1수정 단위가 테스트를 통과하면 아래 순서로 마무리한다.

1. **`PROGRESS.md` 갱신:** 현재 위치, 승인 여부, 핵심 결정(3줄 이내), 다음 읽을 파일, 다음 액션만 간결하게 업데이트한다.
2. **변경 범위 점검 및 Git 커밋 (`rtk` 우선 사용):**
   ```bash
   rtk git status        # 폴백: git status
   rtk git diff --stat   # 폴백: git diff --stat
   git add <변경된_관련_파일만_지정>
   git commit -m "[PhaseN/P0X] 간결한 작업 요약"
   ```
- **Verification:** `.env`, `.venv/`, `outputs/` 임시 파일이나 민감 정보가 커밋에 포함되지 않았는지 확인하고, 채팅 기록 없이 `PROGRESS.md`만 읽어도 다음 작업자가 현재 위치와 다음 할 일을 파악할 수 있어야 한다.

---

## 6. 세션 초기화(컨텍스트 리셋) 절차
대화 길이가 길어지거나 Phase가 전환될 때 새 세션을 연다.

1. 직전 세션 종료 전 `PROGRESS.md` 갱신 및 Git 커밋 완료 여부를 확인한다.
2. **일상 구현 턴 재개 (기본 — `HANDOFF.md` 생략):**
   > `@AGENTS.md`, `@PROGRESS.md`, 그리고 `PROGRESS.md`에 적힌 현재 단계 카드만 읽고 다음 액션을 진행해 줘.
3. **Phase 전환 시 재개 (`HANDOFF.md` 해당 Phase 섹션만 참조):**
   > `@AGENTS.md`, `@PROGRESS.md`, `@HANDOFF.md`(다음 Phase 섹션만)를 읽고 다음 Phase 구현 계획을 요약해 줘.

---

## 7. CLI 토큰 최적화 절차 (RTK & Graft — 범용 재사용)
특정 PC의 절대경로를 하드코딩하지 않고 PATH 사전 점검(`command -v`) 기반으로 동작하며, 미설치 환경에서는 기본 명령으로 자동 폴백한다.

### 7.1 사전 점검 (환경 확인)
```bash
command -v rtk   && echo "[OK] rtk 사용 가능"   || echo "[INFO] rtk 미설치 -> 기본 명령 폴백"
command -v graft && echo "[OK] graft 사용 가능" || echo "[INFO] graft 미설치 -> 부분 열람 폴백"
```

### 7.2 RTK — 출력 토큰 압축 (핵심 명령)
출력이 긴 셸 명령 실행 시 `rtk` 래퍼를 우선 사용한다. 단, 소형 파일·특정 라인 확인은 에이전트 내장 부분 읽기 도구가 더 저렴하므로 무리한 `rtk read` 강제는 지양한다.

| 용도 | RTK 명령 (우선) | 폴백 명령 | 비고 |
|---|---|---|---|
| 디렉토리/탐색 | `rtk ls .` / `rtk find .` | `ls` / `find` | 트리·목록 압축 |
| 내용 검색 | `rtk grep "<패턴>"` | `grep` | 파일별 그룹핑·압축 |
| Git 점검 | `rtk git status` / `rtk git diff` | `git status` / `git diff` | 컴팩트 변경 요약 |
| 테스트 실행 | `rtk pytest tests -q` (타 언어: `rtk test`) | `python -m pytest tests -q` | 실패 중심 압축 출력 |
| 에러만 추출 | `rtk err <명령>` | 원본 명령 | 경고·오류만 필터링 |
| JSON/raw/통계 | `rtk json <명령>` / `rtk run <명령>` / `rtk gain` | - | 절약량 주기적 확인 |

### 7.3 Graft — 구조·다수 파일 탐색 압축 (손익분기점 적용)
- **사용 기준:** 전체 구조 파악·다수 파일 영향 분석(`P02_ANALYSIS` 등)에서 우선 사용한다. 경로가 확정된 **단일 파일 1~2개 수정(`P04_BUILD`)** 은 불필요한 턴 증가를 막기 위해 원본 부분 열람을 허용한다.
- **실행 순서:**
  1. `graft/` 존재 확인 (`rtk ls ./graft/`).
  2. 없으면 정적 빌드: `DO_NOT_TRACK=1 rtk graft build .` *(주의: `--deep`은 내부 LLM 토큰 소비가 크므로 대형 코드베이스·사용자 요청 시에만 사용)*.
  3. 구조 탐색 시 `graft/src/*.md`, `rtk graft skeleton <파일>`, `rtk graft callers "<함수>"`, `rtk graft ask "<질의>"`를 우선 활용.
  4. 구조 변경 후 신선도 확인: `rtk graft check` → 변경 감지 시 `DO_NOT_TRACK=1 rtk graft build .` 재실행.
- **보안·위생 4항목:** `DO_NOT_TRACK=1` 필수 / 전역 `npm install -g` 금지 / `--ignore-scripts` 준수 / `./graft/`는 `.gitignore`에 등록해 커밋 금지.

### 7.4 턴·컨텍스트 압축 원칙
- 독립적인 파일 읽기·검색은 한 턴에 병렬(배치) 실행해 대화 재전송 토큰을 줄인다.
- 긴 로그·산출물 전체 열람 대신 `rtk err` 및 필요한 라인 범위만 확인한다.
- 매 답변마다 내용을 파일로 중복 출력·저장하는 규칙(`SAVE_FILE_COMMAND`류)은 출력 토큰을 2배 이상 낭비하므로 사용하지 않고, `PROGRESS.md`와 단계 공식 산출물만 단일 진실원천으로 유지한다.
