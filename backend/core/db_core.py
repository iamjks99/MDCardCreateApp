from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import threading
from typing import Any, Dict, List, Optional, Tuple
import uuid

from backend.core.log_core import ExecutionLogger

_DB_THREAD_LOCKS: Dict[str, threading.Lock] = {}
_DB_REGISTRY_LOCK = threading.Lock()


def _get_path_lock(db_path: Path) -> threading.Lock:
    key = str(db_path.resolve())
    with _DB_REGISTRY_LOCK:
        if key not in _DB_THREAD_LOCKS:
            _DB_THREAD_LOCKS[key] = threading.Lock()
        return _DB_THREAD_LOCKS[key]


def _safe_filename_part(value: str, limit: int = 24) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9가-힣_.-]+", "_", value.strip())
    return (cleaned[:limit] or "item").strip("_") or "item"


class JsonStorageCore:
    """
    로컬 SQLite JSON 저장소 코어.
    PostgreSQL(JSONB) / MySQL 8.0+(JSON)과 동일한:
    - Phase 2 프로젝트 테이블: project_id(PK, UUID4) + (user_id, topic) 유니크 키 + version 관리
    - 레거시 v3 카드 테이블: (user_id, topic) 유니크 키 + version 관리
    """

    def __init__(self, db_path: Path, logger: ExecutionLogger) -> None:
        self.db_path = Path(db_path)
        self.logger = logger
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._thread_lock = _get_path_lock(self.db_path)
        self._init_db()

    def _init_db(self) -> None:
        with self._thread_lock:
            with sqlite3.connect(self.db_path, timeout=10.0) as conn:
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
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS md_projects_json (
                        project_id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        topic TEXT NOT NULL,
                        code TEXT NOT NULL,
                        domain TEXT NOT NULL,
                        current_stage TEXT NOT NULL,
                        version INTEGER NOT NULL DEFAULT 1,
                        project_doc_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        UNIQUE(user_id, topic)
                    )
                    """
                )
                conn.commit()

    # ------------------------------------------------------------------
    # 레거시 v3 호환 API (card_service.py / test_architecture.py 유지)
    # ------------------------------------------------------------------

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
                    with self._thread_lock:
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
            fb_file = fb_dir / f"{_safe_filename_part(user_id)}_{_safe_filename_part(topic, 18)}.json"
            fb_file.write_text(
                json.dumps(
                    {"status": "RECOVERED_FALLBACK", "error": str(exc), "card_doc": card_doc},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            self.logger.write("WARN", f"DB 폴백 JSON 저장 완료: {fb_file}")
            return False, {"record_key": f"fallback:{key}", "version": 1, "fallback_file": str(fb_file)}

    # ------------------------------------------------------------------
    # Phase 2 프로젝트 저장소 API: project_id(PK) + (user_id, topic) 유니크 키
    # ------------------------------------------------------------------

    async def upsert_project(
        self,
        project_doc: Dict[str, Any],
        simulate_error: bool = False,
    ) -> Tuple[bool, Dict[str, Any]]:
        user_id = str(project_doc["user_id"])
        topic = str(project_doc["topic"])
        code = str(project_doc.get("code") or "CUSTOM_TOPIC")
        domain = str(project_doc.get("resolved_domain") or project_doc.get("domain") or "general")
        current_stage = str(project_doc.get("current_stage") or "P01_PLAN")
        record_key = f"{user_id}:{topic}"

        try:
            if simulate_error:
                raise ConnectionError("프로젝트 DB 연결 오류 시뮬레이션")
            async with self._lock:
                def _tx() -> Dict[str, Any]:
                    with self._thread_lock:
                        with sqlite3.connect(self.db_path, timeout=10.0) as conn:
                            cur = conn.execute(
                                "SELECT project_id, version, created_at FROM md_projects_json WHERE user_id = ? AND topic = ?",
                                (user_id, topic),
                            )
                            row = cur.fetchone()
                            now_iso = datetime.now(timezone.utc).isoformat()
                            if row:
                                project_id = str(row[0])
                                next_ver = int(row[1]) + 1
                                created_at = str(row[2])
                            else:
                                project_id = str(project_doc.get("project_id") or uuid.uuid4())
                                next_ver = 1
                                created_at = now_iso

                            stored_doc = dict(project_doc)
                            stored_doc["project_id"] = project_id
                            stored_doc["version"] = next_ver
                            stored_doc["current_stage"] = current_stage
                            stored_doc["created_at"] = created_at
                            stored_doc["updated_at"] = now_iso

                            conn.execute(
                                """
                                INSERT INTO md_projects_json (
                                    project_id, user_id, topic, code, domain, current_stage,
                                    version, project_doc_json, created_at, updated_at
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ON CONFLICT(user_id, topic) DO UPDATE SET
                                    code = excluded.code,
                                    domain = excluded.domain,
                                    current_stage = excluded.current_stage,
                                    version = excluded.version,
                                    project_doc_json = excluded.project_doc_json,
                                    updated_at = excluded.updated_at
                                """,
                                (
                                    project_id,
                                    user_id,
                                    topic,
                                    code,
                                    domain,
                                    current_stage,
                                    next_ver,
                                    json.dumps(stored_doc, ensure_ascii=False),
                                    created_at,
                                    now_iso,
                                ),
                            )
                            conn.commit()
                            return stored_doc

                stored = await asyncio.to_thread(_tx)
                self.logger.write(
                    "INFO",
                    f"프로젝트 DB 저장 성공: project_id={stored['project_id']}, key={record_key}, v={stored['version']}",
                )
                return True, stored
        except Exception as exc:
            self.logger.write("ERROR", f"프로젝트 DB 저장 실패({record_key}): {exc}")
            fb_dir = self.db_path.parent / "fallback_db"
            fb_dir.mkdir(parents=True, exist_ok=True)
            fb_file = fb_dir / f"project_{_safe_filename_part(user_id)}_{_safe_filename_part(topic, 18)}.json"
            fallback_id = str(project_doc.get("project_id") or uuid.uuid4())
            fb_payload = {
                "status": "RECOVERED_FALLBACK",
                "error": str(exc),
                "project_id": fallback_id,
                "project_doc": project_doc,
            }
            fb_file.write_text(json.dumps(fb_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            self.logger.write("WARN", f"프로젝트 DB 폴백 JSON 저장 완료: {fb_file}")
            return False, {
                "project_id": fallback_id,
                "record_key": f"fallback:{record_key}",
                "version": 1,
                "fallback_file": str(fb_file),
            }

    async def list_projects(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        def _query() -> List[Dict[str, Any]]:
            with self._thread_lock:
                with sqlite3.connect(self.db_path, timeout=10.0) as conn:
                    if user_id:
                        rows = conn.execute(
                            """
                            SELECT project_id, user_id, topic, code, domain, current_stage,
                                   version, project_doc_json, created_at, updated_at
                            FROM md_projects_json
                            WHERE user_id = ?
                            ORDER BY updated_at DESC, version DESC
                            """,
                            (user_id.strip(),),
                        ).fetchall()
                    else:
                        rows = conn.execute(
                            """
                            SELECT project_id, user_id, topic, code, domain, current_stage,
                                   version, project_doc_json, created_at, updated_at
                            FROM md_projects_json
                            ORDER BY updated_at DESC, version DESC
                            """
                        ).fetchall()

            summaries: List[Dict[str, Any]] = []
            for row in rows:
                doc = json.loads(row[7])
                summaries.append(
                    {
                        "project_id": row[0],
                        "user_id": row[1],
                        "topic": row[2],
                        "code": row[3],
                        "domain": row[4],
                        "domain_name": doc.get("domain_name", row[4]),
                        "tech_stack": doc.get("tech_stack", ""),
                        "current_stage": row[5],
                        "completed": bool(doc.get("completed", False)),
                        "version": int(row[6]),
                        "document_count": len(doc.get("documents") or {}),
                        "stage_states": doc.get("stage_states") or {},
                        "created_at": row[8],
                        "updated_at": row[9],
                    }
                )
            return summaries

        return await asyncio.to_thread(_query)

    async def get_project_by_id(self, project_id: str) -> Optional[Dict[str, Any]]:
        def _query() -> Optional[Dict[str, Any]]:
            with self._thread_lock:
                with sqlite3.connect(self.db_path, timeout=10.0) as conn:
                    row = conn.execute(
                        "SELECT project_doc_json FROM md_projects_json WHERE project_id = ?",
                        (project_id,),
                    ).fetchone()
                    if not row:
                        return None
                    return json.loads(row[0])

        return await asyncio.to_thread(_query)

    async def update_project_document(
        self,
        project_id: str,
        updated_doc: Dict[str, Any],
        current_stage: str,
        expected_version: Optional[int] = None,
    ) -> Dict[str, Any]:
        async with self._lock:
            def _tx() -> Dict[str, Any]:
                with self._thread_lock:
                    with sqlite3.connect(self.db_path, timeout=10.0) as conn:
                        row = conn.execute(
                            "SELECT version, created_at FROM md_projects_json WHERE project_id = ?",
                            (project_id,),
                        ).fetchone()
                        if not row:
                            raise KeyError(f"프로젝트를 찾을 수 없습니다: {project_id}")
                        cur_ver = int(row[0])
                        created_at = str(row[1])
                        if expected_version is not None and cur_ver != expected_version:
                            raise ValueError(
                                f"낙관적 버전 충돌: expected={expected_version}, actual={cur_ver}"
                            )
                        next_ver = cur_ver + 1
                        now_iso = datetime.now(timezone.utc).isoformat()
                        doc_to_save = dict(updated_doc)
                        doc_to_save["project_id"] = project_id
                        doc_to_save["version"] = next_ver
                        doc_to_save["current_stage"] = current_stage
                        doc_to_save["created_at"] = created_at
                        doc_to_save["updated_at"] = now_iso

                        conn.execute(
                            """
                            UPDATE md_projects_json
                            SET current_stage = ?,
                                version = ?,
                                project_doc_json = ?,
                                updated_at = ?
                            WHERE project_id = ?
                            """,
                            (
                                current_stage,
                                next_ver,
                                json.dumps(doc_to_save, ensure_ascii=False),
                                now_iso,
                                project_id,
                            ),
                        )
                        conn.commit()
                        return doc_to_save

            saved = await asyncio.to_thread(_tx)
            self.logger.write(
                "INFO",
                f"프로젝트 상태 갱신 성공: project_id={project_id}, stage={current_stage}, v={saved['version']}",
            )
            return saved
