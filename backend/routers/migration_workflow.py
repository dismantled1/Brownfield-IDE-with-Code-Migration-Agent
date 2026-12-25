"""
Migration Workflow Router — REST Endpoints for End-to-End Migration Orchestration (Phase 6)
========================================================================================
Exposes endpoints to trigger, pause, resume, cancel, apply, and rollback migrations,
and fetch real-time status and historical logs.
"""

import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from backend.models.schemas import MigrationAnalysisRequest, SuccessResponse
from backend.services.migration_workflow_service import workflow_service
from backend.routers.filesystem import get_project_root

logger = logging.getLogger(__name__)

router = APIRouter()


class ApplyWorkflowRequest(BaseModel):
    applied_by: Optional[str] = Field(default="Local Developer", description="User applying the migration")


class RollbackWorkflowRequest(BaseModel):
    migration_id: str = Field(..., description="Migration ID to revert")


@router.post("/start", summary="Start end-to-end migration workflow")
async def start_workflow(
    req: MigrationAnalysisRequest,
    project_root: str = Depends(get_project_root)
):
    try:
        workflow_service.start_workflow(project_root, req)
        return {"success": True, "message": "Migration workflow initiated."}
    except Exception as exc:
        logger.error(f"Failed to start migration workflow: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/status", summary="Get current migration workflow status")
async def get_workflow_status():
    try:
        return workflow_service.get_status()
    except Exception as exc:
        logger.error(f"Failed to fetch workflow status: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/pause", summary="Pause migration workflow")
async def pause_workflow():
    try:
        workflow_service.pause_workflow()
        return {"success": True, "message": "Migration workflow paused."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/resume", summary="Resume migration workflow")
async def resume_workflow():
    try:
        workflow_service.resume_workflow()
        return {"success": True, "message": "Migration workflow resumed."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/cancel", summary="Cancel migration workflow")
async def cancel_workflow():
    try:
        workflow_service.cancel_workflow()
        return {"success": True, "message": "Migration workflow cancelled."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/apply", summary="Apply approved migration files")
async def apply_workflow(req: ApplyWorkflowRequest):
    try:
        report = await workflow_service.apply_migration(applied_by=req.applied_by)
        return report
    except Exception as exc:
        logger.error(f"Failed to apply migration: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))



@router.post("/rollback", summary="Rollback migration changes")
async def rollback_workflow(req: RollbackWorkflowRequest):
    try:
        res = await workflow_service.rollback_migration(req.migration_id)
        return {"success": True, **res}
    except Exception as exc:
        logger.error(f"Failed to rollback migration: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/history", summary="Get migration workflow runs history")
async def get_workflow_history():
    try:
        return {"success": True, "history": workflow_service.get_history()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
