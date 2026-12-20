from datetime import datetime
from pathlib import Path
from typing import List


class ExecutionLogger:
    def __init__(self, log_file: Path) -> None:
        self.log_file = log_file
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self._lines: List[str] = []

    def write(self, level: str, message: str) -> str:
        line = f"[{datetime.now().isoformat()}] [{level.upper()}] {message}"
        self._lines.append(line)
        return line

    def flush(self) -> Path:
        self.log_file.write_text("\n".join(self._lines) + ("\n" if self._lines else ""), encoding="utf-8")
        return self.log_file
