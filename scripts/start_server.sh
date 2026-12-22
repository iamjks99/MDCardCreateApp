#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-8088}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PS_SCRIPT="$(cygpath -w "${SCRIPT_DIR}/start_server.ps1" 2>/dev/null || echo "${SCRIPT_DIR}/start_server.ps1")"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "${PS_SCRIPT}" -Port "${PORT}"
