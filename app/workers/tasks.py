"""
Celery tasks for async evaluation processing.
"""
import asyncio
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.workers.celery_app import celery_app
from app.core.config import settings
from app.db.models import EvaluationJob, JobStatus
from app.services.evaluation_service import EvaluationService


# Create database session for Celery workers
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


@celery_app.task(bind=True, name="tasks.evaluate_candidate")
def evaluate_candidate_task(
    self,
    job_id: str,
    cv_document_id: str,
    project_document_id: str,
    job_description: str,
    case_study: str,
    cv_rubric: str,
    project_rubric: str
):
    """
    Celery task for evaluating a candidate.
    
    This task runs asynchronously in the background.
    """
    db = SessionLocal()
    
    try:
        # Update job status to processing
        job = db.query(EvaluationJob).filter(EvaluationJob.id == job_id).first()
        if job:
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.utcnow()
            job.current_stage = "initializing"
            job.celery_task_id = self.request.id
            db.commit()
        
        # Run evaluation (sync wrapper for async function)
        print(f"🚀 Starting evaluation for job {job_id}...")
        
        result = asyncio.run(
            EvaluationService.evaluate_candidate(
                job_id=job_id,
                cv_document_id=cv_document_id,
                project_document_id=project_document_id,
                job_description=job_description,
                case_study=case_study,
                cv_rubric=cv_rubric,
                project_rubric=project_rubric,
                db=db
            )
        )
        
        # Update job status to completed
        if job:
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.current_stage = "completed"
            job.progress_percentage = 100.0
            db.commit()
        
        print(f" Evaluation completed for job {job_id}")
        
        return {
            "job_id": job_id,
            "status": "completed",
            "result_id": result.id
        }
        
    except Exception as e:
        # Update job status to failed
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            job.retry_count += 1
            db.commit()
        
        print(f"❌ Evaluation failed for job {job_id}: {str(e)}")
        
        raise
        
    finally:
        db.close()


def evaluate_candidate_sync(
    job_id: str,
    cv_document_id: str,
    project_document_id: str,
    job_description: str,
    case_study: str,
    cv_rubric: str,
    project_rubric: str
):
    """
    Synchronous version of candidate evaluation (fallback when Redis/Celery unavailable).
    
    This function runs synchronously in the same process.
    """
    from app.api.routes.logs import add_log_to_memory
    
    db = SessionLocal()
    
    try:
        # Update job status to processing
        job = db.query(EvaluationJob).filter(EvaluationJob.id == job_id).first()
        if job:
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.utcnow()
            job.current_stage = "initializing (sync mode)"
            db.commit()
        
        add_log_to_memory("INFO", f"📋 Job {job_id[:8]} - Status: PROCESSING", "worker")
        
        # Run evaluation (sync wrapper for async function)
        print(f"🚀 Starting sync evaluation for job {job_id}...")
        add_log_to_memory("INFO", "📄 Evaluating CV document...", "worker")
        
        result = asyncio.run(
            EvaluationService.evaluate_candidate(
                job_id=job_id,
                cv_document_id=cv_document_id,
                project_document_id=project_document_id,
                job_description=job_description,
                case_study=case_study,
                cv_rubric=cv_rubric,
                project_rubric=project_rubric,
                db=db
            )
        )
        
        # Update job status to completed
        if job:
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.current_stage = "completed"
            job.progress_percentage = 100.0
            db.commit()
        
        print(f"✅ Sync evaluation completed for job {job_id}")
        add_log_to_memory("SUCCESS", f"✅ Evaluation completed for job {job_id[:8]}", "worker")
        add_log_to_memory("INFO", f"📊 Results ready - Check status for details", "worker")
        
        return {
            "job_id": job_id,
            "status": "completed",
            "result_id": result.id
        }
        
    except Exception as e:
        # Update job status to failed
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            job.retry_count += 1
            db.commit()
        
        print(f"❌ Sync evaluation failed for job {job_id}: {str(e)}")
        add_log_to_memory("ERROR", f"❌ Evaluation failed: {str(e)[:100]}", "worker")
        
        raise
        
    finally:
        db.close()
