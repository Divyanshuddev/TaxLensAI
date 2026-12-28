from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.audit import AnalysisJob
from app.models.auth import User
from app.models.bills import Bill
from app.schemas.bills import AnalysisJobOut
from app.services.job_service import run_analysis_job, stream_job_events

router = APIRouter(prefix="/jobs", tags=["Processing Jobs"])


def _owned_job(db: Session, job_id: str, user: User) -> AnalysisJob:
    job = db.get(AnalysisJob, job_id)
    if not job or (job.user_id != user.id and user.role != "admin"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job


@router.get("/{job_id}", response_model=AnalysisJobOut)
def get_job(job_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return AnalysisJobOut.model_validate(_owned_job(db, job_id, user))


@router.get("/{job_id}/stream")
async def stream_job(job_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_job(db, job_id, user)
    return StreamingResponse(
        stream_job_events(job_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{job_id}/cancel", response_model=AnalysisJobOut)
def cancel_job(job_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(db, job_id, user)
    if job.status in {"completed", "failed", "cancelled"}:
        return AnalysisJobOut.model_validate(job)
    job.cancel_requested = True
    job.status = "cancelled"
    job.current_stage = "cancelled"
    bill = db.get(Bill, job.bill_id)
    if bill and bill.status == "processing":
        bill.status = "uploaded"
    db.commit()
    db.refresh(job)
    return AnalysisJobOut.model_validate(job)


@router.post("/{job_id}/retry", response_model=AnalysisJobOut, status_code=status.HTTP_202_ACCEPTED)
def retry_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    old_job = _owned_job(db, job_id, user)
    bill = db.get(Bill, old_job.bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="Associated bill not found.")
    new_job = AnalysisJob(
        bill_id=bill.id,
        user_id=user.id,
        status="queued",
        current_stage="queued",
        stage_index=0,
        total_stages=10,
        progress_percent=0,
        stage_history=[],
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    background_tasks.add_task(
        run_analysis_job,
        new_job.id,
        bool(bill.allow_external_ai and user.ai_consent_given),
        user.profile.preferred_language if user.profile else "en",
    )
    return AnalysisJobOut.model_validate(new_job)
