from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Dict, Optional

from dotenv import load_dotenv

_DSN_CRED_RE = re.compile(r"(://[^:/\s]+:)([^@\s]+)(@)")


def mask_dsn(value: str) -> str:
    if not value:
        return ""
    return _DSN_CRED_RE.sub(r"\1***\3", value)


def mask_secret_value(value: str) -> str:
    if not value:
        return ""
    return "***MASKED***"


@dataclass(frozen=True)
class AppSettings:
    app_env: str = "local"
    db_mode: str = "sqlite"
    output_dir: Path = Path("outputs")
    sqlite_path: Path = Path("outputs/md_cards_local.db")
    generator_mode: str = "template"
    postgres_dsn: str = ""
    mysql_dsn: str = ""
    llm_api_key: str = ""

    def to_safe_dict(self) -> Dict[str, str]:
        """민감 정보(비밀번호·API 키)를 완전히 마스킹한 설정 요약 딕셔너리."""
        return {
            "app_env": self.app_env,
            "db_mode": self.db_mode,
            "output_dir": str(self.output_dir),
            "sqlite_path": str(self.sqlite_path),
            "generator_mode": self.generator_mode,
            "postgres_dsn": mask_dsn(self.postgres_dsn),
            "mysql_dsn": mask_dsn(self.mysql_dsn),
            "llm_api_key": mask_secret_value(self.llm_api_key),
        }


def load_settings(
    env_file: Optional[Path] = None,
    *,
    output_dir_override: Optional[str | Path] = None,
    sqlite_path_override: Optional[str | Path] = None,
    generator_mode_override: Optional[str] = None,
) -> AppSettings:
    """
    .env 파일과 프로세스 환경변수를 안전하게 로드한다.
    - OS 환경변수가 .env보다 우선한다(override=False).
    - 민감 값은 AppSettings 내부에만 보관하며, 외부 출력/로그에는 반드시 to_safe_dict()를 사용한다.
    """
    target_env = Path(env_file) if env_file is not None else Path(".env")
    if target_env.exists() and target_env.is_file():
        load_dotenv(dotenv_path=target_env, override=False)

    app_env = (os.getenv("APP_ENV") or "local").strip() or "local"
    db_mode = (os.getenv("DB_MODE") or os.getenv("DB_BACKEND") or "sqlite").strip().lower() or "sqlite"

    if output_dir_override is not None:
        out_dir = Path(output_dir_override)
    else:
        out_dir = Path((os.getenv("OUTPUT_DIR") or "outputs").strip() or "outputs")

    if sqlite_path_override is not None:
        db_path = Path(sqlite_path_override)
    elif output_dir_override is not None:
        db_path = out_dir / "md_cards_local.db"
    else:
        raw_sqlite = (os.getenv("SQLITE_PATH") or "").strip()
        db_path = Path(raw_sqlite) if raw_sqlite else (out_dir / "md_cards_local.db")

    gen_mode = (
        generator_mode_override
        if generator_mode_override is not None
        else (os.getenv("GENERATOR_MODE") or "template")
    )
    gen_mode = gen_mode.strip().lower() or "template"

    return AppSettings(
        app_env=app_env,
        db_mode=db_mode,
        output_dir=out_dir,
        sqlite_path=db_path,
        generator_mode=gen_mode,
        postgres_dsn=(os.getenv("POSTGRES_DSN") or "").strip(),
        mysql_dsn=(os.getenv("MYSQL_DSN") or "").strip(),
        llm_api_key=(os.getenv("LLM_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip(),
    )
