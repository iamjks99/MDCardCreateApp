import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, Tuple

from backend.core.log_core import ExecutionLogger


class JsonStorageCore:
    """
    로컬 SQLite JSON 저장소 코어.
    PostgreSQL(JSONB) / MySQL 8.0+(JSON)과 동일한 (user_id, topic) 유니크 키 및 version 관리를 제공한다.
    """

    def __init__(self, db_path: Path, logger: ExecutionLogger) -> None:
        self.db_path = db_path
        self.logger = logger
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS md_cards_json (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    card_doc_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, topic)
                )
                """
            )
            conn.commit()

    async def upsert_json_doc(
        self,
        card_doc: Dict[str, Any],
        simulate_error: bool = False,
    ) -> Tuple[bool, Dict[str, Any]]:
        key = card_doc["record_key"]
        user_id = card_doc["user_id"]
        topic = card_doc["topic"]
        await asyncio.sleep(0.004)
        try:
            if simulate_error:
                raise ConnectionError("JSON DB 연결 오류 시뮬레이션")
            async with self._lock:
                def _tx() -> Dict[str, Any]:
                    with sqlite3.connect(self.db_path, timeout=10.0) as conn:
                        cur = conn.execute(
                            "SELECT version FROM md_cards_json WHERE user_id = ? AND topic = ?",
                            (user_id, topic),
                        )
                        row = cur.fetchone()
                        next_ver = (row[0] + 1) if row else 1
                        now_iso = datetime.now(timezone.utc).isoformat()
                        conn.execute(
                            """
                            INSERT INTO md_cards_json (user_id, topic, version, card_doc_json, updated_at)
                            VALUES (?, ?, ?, ?, ?)
                            ON CONFLICT(user_id, topic) DO UPDATE SET
                                version = excluded.version,
                                card_doc_json = excluded.card_doc_json,
                                updated_at = excluded.updated_at
                            """,
                            (user_id, topic, next_ver, json.dumps(card_doc, ensure_ascii=False), now_iso),
                        )
                        conn.commit()
                        return {"record_key": key, "version": next_ver, "updated_at": now_iso}

                meta = await asyncio.to_thread(_tx)
                self.logger.write("INFO", f"DB JSON 저장 성공: key={key}, v={meta['version']}")
                return True, meta
        except Exception as exc:
            self.logger.write("ERROR", f"DB JSON 저장 실패({key}): {exc}")
            fb_dir = self.db_path.parent / "fallback_db"
            fb_dir.mkdir(parents=True, exist_ok=True)
            fb_file = fb_dir / f"{user_id}_{topic[:18].replace(' ', '_')}.json"
            fb_file.write_text(
                json.dumps({"status": "RECOVERED_FALLBACK", "error": str(exc), "card_doc": card_doc}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            self.logger.write("WARN", f"DB 폴백 JSON 저장 완료: {fb_file}")
            return False, {"record_key": f"fallback:{key}", "version": 1, "fallback_file": str(fb_file)}
