from __future__ import annotations

import asyncio
import io
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple
import zipfile

from backend.core.config import AppSettings
from backend.core.db_core import JsonStorageCore
from backend.core.file_core import write_text_with_fallback
from backend.core.log_core import ExecutionLogger
from backend.domain.card_business import generate_project_card_bundle
from backend.domain.generator import create_content_generator
from backend.domain.models import StageCode
from backend.domain.stage_gate import StageGateError, approve_stage, reject_stage


def _safe_zip_stem(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", (raw or "").strip())
    return (cleaned.strip("_") or "project")[:48]


class ProjectService:
    """
    Phase 2 프로젝트 생성·조회·단계 승인/반려·ZIP 내보내기 오케스트레이션 서비스.
    """

    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.output_dir = Path(settings.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = ExecutionLogger(self.output_dir / "execution.log")
        self.db = JsonStorageCore(settings.sqlite_path, self.logger)

    async def create_or_update_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        req_mode = str(payload.get("generator_mode") or self.settings.generator_mode or "template")
        generator = create_content_generator(
            req_mode,
            api_key=self.settings.llm_api_key,
            fallback_to_template=True,
        )
        bundle = generate_project_card_bundle(payload, logger=self.logger, generator=generator)

        spec_dict = bundle.spec.to_dict()
        documents_map: Dict[str, Dict[str, Any]] = {
            rel_path: {
                "relative_path": doc.relative_path,
                "doc_type": doc.doc_type,
                "title": doc.title,
                "stage_code": doc.stage_code,
                "content": doc.content,
            }
            for rel_path, doc in bundle.documents.items()
        }

        project_doc: Dict[str, Any] = {
            **spec_dict,
            "domain": bundle.spec.resolved_domain,
            "generator_name": bundle.generator_name,
            "current_stage": StageCode.P01_PLAN.value,
            "completed": False,
            "approval_history": [],
            "documents": documents_map,
            "warnings": list(bundle.warnings),
        }

        ok, stored = await self.db.upsert_project(project_doc)
        project_id = str(stored["project_id"])
        project_dir = self.output_dir / "projects" / project_id

        write_tasks = [
            write_text_with_fallback(project_dir / rel_path, doc_obj["content"], self.logger)
            for rel_path, doc_obj in documents_map.items()
        ]
        await asyncio.gather(*write_tasks)
        self.logger.flush()

        return {
            "ok": ok,
            "project_id": project_id,
            "saved_dir": str(project_dir),
            "document_count": len(documents_map),
            "project": stored,
        }

    async def list_projects(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return await self.db.list_projects(user_id=user_id)

    async def get_project(self, project_id: str) -> Dict[str, Any]:
        doc = await self.db.get_project_by_id(project_id)
        if doc is None:
            raise StageGateError(404, f"프로젝트를 찾을 수 없습니다: {project_id}")
        return doc

    async def _sync_progress_files_to_disk(self, project_id: str, project_doc: Dict[str, Any]) -> None:
        project_dir = self.output_dir / "projects" / project_id
        docs = project_doc.get("documents") or {}
        tasks = []
        for rel_path in ("PROGRESS.md", "PROGRESS.html"):
            if rel_path in docs:
                tasks.append(
                    write_text_with_fallback(project_dir / rel_path, docs[rel_path]["content"], self.logger)
                )
        if tasks:
            await asyncio.gather(*tasks)

    async def approve_project_stage(
        self,
        project_id: str,
        stage_code: str,
        approver: str = "user",
    ) -> Dict[str, Any]:
        current_doc = await self.get_project(project_id)
        updated_doc = approve_stage(current_doc, stage_code, approver=approver)
        try:
            saved = await self.db.update_project_document(
                project_id,
                updated_doc,
                updated_doc["current_stage"],
                expected_version=current_doc.get("version"),
            )
        except KeyError as exc:
            raise StageGateError(404, str(exc)) from exc
        except ValueError as exc:
            raise StageGateError(409, str(exc)) from exc

        await self._sync_progress_files_to_disk(project_id, saved)
        self.logger.write("INFO", f"[{project_id}] 단계 승인 완료: {stage_code} -> current={saved['current_stage']}")
        self.logger.flush()
        return saved

    async def reject_project_stage(
        self,
        project_id: str,
        stage_code: str,
        reason: str,
        reviewer: str = "user",
    ) -> Dict[str, Any]:
        current_doc = await self.get_project(project_id)
        updated_doc = reject_stage(current_doc, stage_code, reason=reason, reviewer=reviewer)
        try:
            saved = await self.db.update_project_document(
                project_id,
                updated_doc,
                updated_doc["current_stage"],
                expected_version=current_doc.get("version"),
            )
        except KeyError as exc:
            raise StageGateError(404, str(exc)) from exc
        except ValueError as exc:
            raise StageGateError(409, str(exc)) from exc

        await self._sync_progress_files_to_disk(project_id, saved)
        self.logger.write("WARN", f"[{project_id}] 단계 반려 기록: {stage_code} (사유: {reason.strip()})")
        self.logger.flush()
        return saved

    async def export_project_zip(self, project_id: str) -> Tuple[str, bytes]:
        project_doc = await self.get_project(project_id)
        docs = project_doc.get("documents") or {}

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel_path in sorted(docs.keys()):
                content = str(docs[rel_path].get("content", ""))
                zf.writestr(rel_path, content.encode("utf-8"))

        stem = _safe_zip_stem(str(project_doc.get("code") or "project"))
        filename = f"{stem}_{project_id[:8]}.zip"
        self.logger.write("INFO", f"[{project_id}] ZIP 내보내기 완료: {filename} ({len(docs)}건)")
        self.logger.flush()
        return filename, buf.getvalue()
