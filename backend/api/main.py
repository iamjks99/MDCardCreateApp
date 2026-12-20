from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.api.card_service import TOPICS_3, execute_batch, process_single_card
from backend.api.project_service import ProjectService
from backend.core.config import AppSettings, load_settings
from backend.domain.domain_packs import PRESET_SAMPLES, list_domain_packs
from backend.domain.stage_gate import StageGateError


class TestCaseAppend(BaseModel):
    value: str


class TechStackOverride(BaseModel):
    mode: str = "REPLACE"
    value: str = ""


class CardRequest(BaseModel):
    code: str = "CUSTOM_TOPIC"
    user_id: str = "user_web"
    topic: str
    base_stack: str = "FastAPI + Next.js + Flutter + PostgreSQL(JSONB)"
    overrides: Dict[str, Any] = Field(default_factory=dict)
    appends: Dict[str, List[Dict[str, str]]] = Field(default_factory=dict)


class ProjectCreateRequest(BaseModel):
    code: str = "CUSTOM_TOPIC"
    user_id: str = "user_web"
    domain: str = "general"
    topic: str
    purpose: str = ""
    background: str = ""
    target_users: str = ""
    base_stack: str = ""
    overrides: Dict[str, Any] = Field(default_factory=dict)
    appends: Dict[str, Any] = Field(default_factory=dict)
    generator_mode: Optional[str] = None


class StageApproveRequest(BaseModel):
    approver: str = "user"


class StageRejectRequest(BaseModel):
    reason: str = ""
    reviewer: str = "user"


def create_app(settings: Optional[AppSettings] = None) -> FastAPI:
    active_settings = settings or load_settings()
    service = ProjectService(active_settings)

    fastapi_app = FastAPI(title="MDCardCreateApp API", version="4.0.0")
    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    fastapi_app.state.settings = active_settings
    fastapi_app.state.project_service = service

    web_dir = Path(__file__).resolve().parents[2] / "frontend" / "web"
    if web_dir.exists():
        fastapi_app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    @fastapi_app.get("/", include_in_schema=False)
    async def serve_web_index() -> Response:
        index_path = web_dir / "index.html"
        if index_path.exists():
            return FileResponse(index_path, media_type="text/html; charset=utf-8")
        raise HTTPException(status_code=404, detail="웹 UI index.html 파일을 찾을 수 없습니다.")

    # ------------------------------------------------------------------
    # 헬스체크 및 메타 조회
    # ------------------------------------------------------------------

    @fastapi_app.get("/health")
    async def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "stack": "FastAPI + Python + SQLite/PostgreSQL(JSONB)/MySQL(JSON)",
            "config": active_settings.to_safe_dict(),
        }

    @fastapi_app.get("/api/domains")
    async def get_domains() -> Dict[str, Any]:
        return {"domains": list_domain_packs()}

    @fastapi_app.get("/api/presets")
    async def get_presets() -> Dict[str, Any]:
        return {"presets": PRESET_SAMPLES}

    # ------------------------------------------------------------------
    # Phase 2 핵심 API 5종: 프로젝트 생성·조회·승인·반려·ZIP 내보내기
    # ------------------------------------------------------------------

    @fastapi_app.post("/api/projects", status_code=201)
    async def create_project(req: ProjectCreateRequest) -> Dict[str, Any]:
        try:
            return await service.create_or_update_project(req.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @fastapi_app.get("/api/projects")
    async def list_projects(user_id: Optional[str] = Query(default=None)) -> Dict[str, Any]:
        items = await service.list_projects(user_id=user_id)
        return {"count": len(items), "projects": items}

    @fastapi_app.get("/api/projects/{project_id}")
    async def get_project(project_id: str) -> Dict[str, Any]:
        try:
            return await service.get_project(project_id)
        except StageGateError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    @fastapi_app.post("/api/projects/{project_id}/stages/{stage_code}/approve")
    async def approve_project_stage(
        project_id: str,
        stage_code: str,
        req: Optional[StageApproveRequest] = None,
    ) -> Dict[str, Any]:
        approver = req.approver if req else "user"
        try:
            saved = await service.approve_project_stage(project_id, stage_code, approver=approver)
            return {"ok": True, "project": saved}
        except StageGateError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    @fastapi_app.post("/api/projects/{project_id}/stages/{stage_code}/reject")
    async def reject_project_stage(
        project_id: str,
        stage_code: str,
        req: StageRejectRequest,
    ) -> Dict[str, Any]:
        try:
            saved = await service.reject_project_stage(
                project_id,
                stage_code,
                reason=req.reason,
                reviewer=req.reviewer,
            )
            return {"ok": True, "project": saved}
        except StageGateError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    @fastapi_app.get("/api/projects/{project_id}/export")
    async def export_project(project_id: str) -> Response:
        try:
            filename, zip_bytes = await service.export_project_zip(project_id)
        except StageGateError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # ------------------------------------------------------------------
    # 레거시 v3 호환 엔드포인트
    # ------------------------------------------------------------------

    @fastapi_app.get("/topics/default")
    async def default_topics() -> List[Dict[str, Any]]:
        return TOPICS_3

    @fastapi_app.post("/cards/generate")
    async def generate_card(req: CardRequest) -> Dict[str, Any]:
        try:
            return await process_single_card(req.model_dump(), output_dir=str(active_settings.output_dir))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @fastapi_app.post("/cards/batch")
    async def generate_batch() -> Dict[str, Any]:
        return await execute_batch(output_dir=str(active_settings.output_dir))

    return fastapi_app


app = create_app()
