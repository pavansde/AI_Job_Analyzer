from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging

from app.api.deps import get_db
from app.services.workflow_service import WorkflowService
from app.models.domain import Match
from app.schemas.api_models import (
    ResumeUploadRequest,
    JobSubmitRequest,
    MatchRequest,
    RewriteRequest,
    ApproveRequest,
    StrategicInsightRequest,
    SimulationRequest,
    GenericResponse,
    ResumeResponse,
    JobResponse,
    RewriteResponse,
    MatchAnalysisResponse,
    SimulationResponse,
)
from app.schemas.common import MatchResult

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/upload_resume", response_model=GenericResponse)
async def upload_resume(request: ResumeUploadRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        resume, version, skills = await service.process_resume_upload(
            request.user_id, request.text
        )
        data = ResumeResponse(
            id=resume.id,
            resume_hash=resume.resume_hash,
            version_id=version.id,
            status=version.status.value,
            skills=skills,
        ).model_dump()
        return GenericResponse(
            success=True, message="Resume uploaded successfully", data=data
        )
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/submit_job", response_model=GenericResponse)
async def submit_job(request: JobSubmitRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        job, skills = await service.process_job_submission(
            request.user_id, request.text
        )
        data = JobResponse(id=job.id, job_hash=job.job_hash, skills=skills).model_dump()
        return GenericResponse(
            success=True, message="Job submitted successfully", data=data
        )
    except Exception as e:
        logger.error(f"Job submission failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/match", response_model=GenericResponse)
async def calculate_match(request: MatchRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        # Get combined deterministic match and strategic analysis
        match_result, gap_response = service.process_match(
            request.resume_id, request.job_id
        )

        # Compose response
        payload = MatchAnalysisResponse(
            match_result=match_result, strategic_gaps=gap_response
        )

        return GenericResponse(
            success=True, message="Match calculated", data=payload.model_dump()
        )
    except Exception as e:
        logger.error(f"Match failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/rewrite", response_model=GenericResponse)
async def rewrite_bullet(request: RewriteRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        # 1. Generate Draft (Deterministic Rewrite)
        draft, new_text = await service.rewrite_bullet(
            request.resume_id,
            request.version_id,
            request.bullet_text,
            request.missing_skills,
        )

        # 2. Level 6 Orchestration: Auto-Simulate Impact
        # We infer the job_id from the latest match associated with this resume version
        # to provide immediate feedback on the rewrite's value.
        simulation_data = None
        last_match = (
            db.query(Match)
            .filter(Match.resume_version_id == request.version_id)
            .order_by(Match.created_at.desc())
            .first()
        )

        if last_match:
            try:
                simulation_data = service.simulate_rewrite_impact(
                    request.resume_id,
                    last_match.job_id,
                    request.missing_skills,
                    original_text=request.bullet_text,
                    rewritten_text=new_text,
                )
            except Exception as sim_error:
                # Fallback: Don't fail the rewrite if simulation fails, just log it
                logger.warning(f"Simulation failed during rewrite flow: {sim_error}")

        data = RewriteResponse(
            original_bullet=request.bullet_text,
            rewritten_bullet=new_text,
            draft_version_id=draft.id,
            status=draft.status.value,
            simulation=simulation_data,
        ).model_dump()

        return GenericResponse(success=True, message="Rewrite suggested", data=data)
    except Exception as e:
        logger.error(f"Rewrite failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/approve", response_model=GenericResponse)
async def approve_version(request: ApproveRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        version = await service.version_manager.approve_version(
            request.resume_id, request.version_id
        )
        return GenericResponse(
            success=True,
            message="Version approved",
            data={"version_id": version.id, "status": version.status.value},
        )
    except Exception as e:
        logger.error(f"Approval failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/history/{resume_id}", response_model=GenericResponse)
def get_history(resume_id: int, db: Session = Depends(get_db)):
    from app.repositories.resume_repo import ResumeRepository

    repo = ResumeRepository(db)
    try:
        history = repo.get_history(resume_id)
        data = [
            {
                "version_id": v.id,
                "version_number": v.version_number,
                "status": v.status.value,
                "created_at": v.created_at,
            }
            for v in history
        ]
        return GenericResponse(success=True, message="History retrieved", data=data)
    except Exception as e:
        logger.error(f"History fetch failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/strategic_insight", response_model=GenericResponse)
def get_strategic_insight(
    request: StrategicInsightRequest, db: Session = Depends(get_db)
):
    service = WorkflowService(db)
    try:
        result = service.get_strategic_gap_analysis(request.resume_id, request.job_id)
        return GenericResponse(
            success=True,
            message="Strategic insights generated",
            data=result.model_dump(),
        )
    except Exception as e:
        logger.error(f"Insight failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/simulate_rewrite", response_model=GenericResponse)
def simulate_rewrite(request: SimulationRequest, db: Session = Depends(get_db)):
    service = WorkflowService(db)
    try:
        result = service.simulate_rewrite_impact(
            request.resume_id, request.job_id, request.skills_to_inject
        )
        return GenericResponse(
            success=True, message="Simulation complete", data=result.model_dump()
        )
    except Exception as e:
        logger.error(f"Simulation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
