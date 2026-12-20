import asyncio
from pathlib import Path
from typing import Tuple

from backend.core.log_core import ExecutionLogger


async def write_text_with_fallback(
    target_path: Path,
    content: str,
    logger: ExecutionLogger,
    simulate_error: bool = False,
) -> Tuple[bool, Path]:
    await asyncio.sleep(0.004)
    try:
        if simulate_error:
            raise OSError("파일 쓰기 오류 시뮬레이션")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(content, encoding="utf-8")
        logger.write("INFO", f"파일 생성 완료: {target_path}")
        return True, target_path
    except Exception as exc:
        logger.write("ERROR", f"파일 생성 실패({target_path}): {exc}")
        fallback_path = target_path.with_suffix(target_path.suffix + ".recovered")
        fallback_path.write_text(content, encoding="utf-8")
        logger.write("WARN", f"폴백 파일 저장 완료: {fallback_path}")
        return False, fallback_path
