#!/usr/bin/env bash
set -u

TARGET_DIR="${TARGET_DIR:-/c/MyProjectsAI/MDCardCreateApp}"
VENV_DIR="${TARGET_DIR}/.venv"

if [ ! -d "$TARGET_DIR" ]; then
    read -r -p "[확인] 대상 폴더($TARGET_DIR)가 없습니다. 생성할까요? (y/n): " CREATE_ANS
    if [[ "$CREATE_ANS" =~ ^[Yy]$ ]]; then
        mkdir -p "$TARGET_DIR" || { echo "[오류] 폴더 생성 실패"; exit 1; }
    else
        echo "[중단] 폴더 생성이 취소되었습니다."
        exit 0
    fi
fi

LOG_DIR="$TARGET_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/install_$(date '+%Y%m%d_%H%M%S').log"
touch "$LOG_FILE"

log_msg() {
    local m="[$(date '+%Y-%m-%d %H:%M:%S')] $1"
    echo "$m"
    echo "$m" >> "$LOG_FILE"
}

check_item() {
    local label="$1"
    local chk="$2"
    local ver="$3"
    local cmd_hint="$4"

    log_msg "[점검] $label 기존 설치 확인 중..."
    if eval "$chk" >/dev/null 2>&1; then
        local v
        v=$(eval "$ver" 2>&1 | head -n 1)
        log_msg "[SKIP] 이미 설치됨: $label ($v)"
        return 0
    fi

    read -r -p "[$label] 미설치입니다. 설치 안내/실행을 진행할까요? (y/n/q): " ans
    case "$ans" in
        [Yy]) log_msg "[선택-Y] $label -> $cmd_hint" ;;
        [Qq]) log_msg "[종료] 사용자 중단"; exit 0 ;;
        *) log_msg "[선택-N] $label 건너뜀" ;;
    esac
}

log_msg "=== 설치 점검 시작 ($TARGET_DIR) ==="
check_item "Git" "command -v git" "git --version" "winget install --id Git.Git -e"
check_item "Python 3" "command -v python3 || command -v python" "python3 --version 2>/dev/null || python --version" "winget install --id Python.Python.3.12 -e"
check_item "PostgreSQL psql" "command -v psql" "psql --version" "PostgreSQL 설치 후 psql 경로 확인"
check_item "Flutter SDK" "command -v flutter" "flutter --version" "Flutter SDK 공식 설치 후 PATH 등록"

PY_BIN="python3"
command -v python3 >/dev/null 2>&1 || PY_BIN="python"
if command -v "$PY_BIN" >/dev/null 2>&1 && [ -f "requirements.txt" ]; then
    read -r -p "[Python 가상환경(.venv) 및 requirements.txt 설치] 진행할까요? (y/n): " vans
    if [[ "$vans" =~ ^[Yy]$ ]]; then
        [ -d "$VENV_DIR" ] || "$PY_BIN" -m venv "$VENV_DIR" >> "$LOG_FILE" 2>&1
        if [ -x "$VENV_DIR/Scripts/pip" ]; then
            "$VENV_DIR/Scripts/pip" install -r requirements.txt >> "$LOG_FILE" 2>&1 && log_msg "[성공] requirements.txt 설치 완료" || log_msg "[WARN] 일부 패키지 설치 실패(로그 확인)"
        fi
    fi
fi

log_msg "=== 설치 점검 완료 | 로그: $LOG_FILE ==="
