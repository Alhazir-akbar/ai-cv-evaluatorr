"""
Evaluation API routes.
"""
import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.db.database import get_db
from app.db.models import EvaluationJob, EvaluationResult, JobStatus, Document, JobRequirement
from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationJobResponse,
    JobStatus as JobStatusSchema,
    EvaluationResultResponse
)
from app.schemas.job_requirement import VectorEvaluationRequest
from app.workers.tasks import evaluate_candidate_task
from app.services.vector_evaluation_service import vector_evaluation_service

router = APIRouter()


# Default reference texts (in real app, these would come from RAG system)
DEFAULT_JOB_DESCRIPTION = """
Senior Backend Engineer

We are looking for an experienced backend engineer with:
- 3+ years of Python development experience
- Strong understanding of RESTful APIs and microservices
- Experience with FastAPI or similar frameworks
- Database design and optimization skills (PostgreSQL preferred)
- Experience with async programming and Celery
- Cloud deployment experience (AWS/GCP)
- Strong problem-solving and debugging skills

Nice to have:
- Experience with LLM/AI integration
- Knowledge of Docker and Kubernetes
- Experience with real-time systems
"""

DEFAULT_CASE_STUDY = """
Build a Document Processing API

Create a REST API that can:
1. Accept PDF document uploads
2. Extract and parse text from PDFs
3. Store documents in a database
4. Provide endpoints to retrieve document metadata and content
5. Implement basic error handling and validation

Technical requirements:
- Use Python with FastAPI
- PostgreSQL for storage
- Proper project structure
- Basic tests
- Clear documentation
"""

DEFAULT_CV_RUBRIC = """
CV Evaluation Criteria:

1. Education (20 points)
   - Relevant degree in Computer Science or related field
   - Academic achievements

2. Experience (30 points)
   - Years of relevant experience
   - Progression in roles
   - Company reputation

3. Skills (25 points)
   - Technical skills match
   - Programming languages
   - Frameworks and tools

4. Projects (15 points)
   - Relevance to role
   - Complexity and scale
   - Personal initiative

5. Certifications (10 points)
   - Relevant certifications
   - Continuous learning
"""

DEFAULT_PROJECT_RUBRIC = """
Project Evaluation Criteria:

1. Problem Understanding (15 points)
   - Clear understanding of requirements
   - Appropriate scope

2. Solution Design (20 points)
   - Architecture quality
   - Design patterns
   - Scalability considerations

3. Technical Implementation (25 points)
   - Code quality
   - Best practices
   - Technology choices

4. Code Quality (20 points)
   - Readability
   - Structure
   - Error handling

5. Documentation (10 points)
   - README clarity
   - Code comments
   - API documentation

6. Testing (10 points)
   - Test coverage
   - Test quality
   - Edge cases
"""


@router.post("/evaluate", response_model=EvaluationJobResponse, status_code=202)
def create_evaluation_job(
    request: EvaluationRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new evaluation job.
    
    This endpoint creates a job and processes it asynchronously using Celery if Redis is available.
    Falls back to synchronous processing if Redis is not available.
    The job status can be checked using the returned job_id.
    
    - **cv_document_id**: UUID of uploaded CV document
    - **project_document_id**: UUID of uploaded project document
    
    Returns job information with status "pending" or "completed".
    """
    # Verify documents exist
    cv_doc = db.query(Document).filter(Document.id == request.cv_document_id).first()
    project_doc = db.query(Document).filter(Document.id == request.project_document_id).first()
    
    if not cv_doc:
        raise HTTPException(status_code=404, detail=f"CV document {request.cv_document_id} not found")
    
    if not project_doc:
        raise HTTPException(status_code=404, detail=f"Project document {request.project_document_id} not found")
    
    # Create evaluation job
    job_id = str(uuid.uuid4())
    job = EvaluationJob(
        id=job_id,
        cv_document_id=request.cv_document_id,
        project_document_id=request.project_document_id,
        status=JobStatus.PENDING,
        progress_percentage=0.0,
        created_at=datetime.utcnow()
    )
    
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Try async processing with Celery, fallback to sync if Redis unavailable
    try:
        # Queue evaluation task
        task = evaluate_candidate_task.delay(
            job_id=job_id,
            cv_document_id=request.cv_document_id,
            project_document_id=request.project_document_id,
            job_description=DEFAULT_JOB_DESCRIPTION,
            case_study=DEFAULT_CASE_STUDY,
            cv_rubric=DEFAULT_CV_RUBRIC,
            project_rubric=DEFAULT_PROJECT_RUBRIC
        )
        
        # Update job with celery task ID
        job.celery_task_id = task.id
        db.commit()
        
        logger.info(f" Job {job_id} queued for async processing (Celery task: {task.id})")
        
        return EvaluationJobResponse(
            job_id=job.id,
            status=job.status.value,
            cv_document_id=job.cv_document_id,
            project_document_id=job.project_document_id,
            created_at=job.created_at,
            message="Evaluation job created and queued for async processing"
        )
        
    except Exception as e:
        # Redis/Celery not available - fallback to synchronous processing
        from app.api.routes.logs import add_log_to_memory
        
        logger.warning(f"⚠ Async processing unavailable (Redis/Celery error): {e}")
        add_log_to_memory("WARNING", f"⚠ Async processing unavailable: {str(e)[:100]}", "api")
        
        logger.info(f"🔄 Falling back to synchronous processing for job {job_id}")
        add_log_to_memory("INFO", f"🔄 Falling back to synchronous processing for job {job_id}", "api")
        
        # Process synchronously
        from app.workers.tasks import evaluate_candidate_sync
        
        try:
            add_log_to_memory("INFO", f"🚀 Starting synchronous evaluation for job {job_id}", "worker")
            
            evaluate_candidate_sync(
                job_id=job_id,
                cv_document_id=request.cv_document_id,
                project_document_id=request.project_document_id,
                job_description=DEFAULT_JOB_DESCRIPTION,
                case_study=DEFAULT_CASE_STUDY,
                cv_rubric=DEFAULT_CV_RUBRIC,
                project_rubric=DEFAULT_PROJECT_RUBRIC
            )
            
            logger.info(f"✅ Job {job_id} completed synchronously")
            add_log_to_memory("SUCCESS", f"✅ Job {job_id} completed synchronously", "worker")
            
            return EvaluationJobResponse(
                job_id=job.id,
                status="completed",
                cv_document_id=job.cv_document_id,
                project_document_id=job.project_document_id,
                created_at=job.created_at,
                message="Evaluation completed synchronously (Redis unavailable)"
            )
            
        except Exception as sync_error:
            logger.error(f"❌ Sync processing failed for job {job_id}: {sync_error}")
            job.status = JobStatus.FAILED
            job.error_message = str(sync_error)
            db.commit()
            raise HTTPException(
                status_code=500,
                detail=f"Evaluation failed: {str(sync_error)}"
            )


@router.get("/evaluate/{job_id}/status", response_model=JobStatusSchema)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the status of an evaluation job.
    
    - **job_id**: Job UUID
    
    Returns current job status and progress.
    """
    job = db.query(EvaluationJob).filter(EvaluationJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobStatusSchema(
        job_id=job.id,
        status=job.status.value,
        current_stage=job.current_stage,
        progress_percentage=job.progress_percentage,
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at
    )


@router.get("/evaluate/{job_id}/result", response_model=EvaluationResultResponse)
def get_evaluation_result(
    job_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the evaluation result for a completed job.
    
    - **job_id**: Job UUID
    
    Returns complete evaluation results including CV analysis, project analysis, and overall summary.
    Only available when job status is "completed".
    """
    # Get job
    job = db.query(EvaluationJob).filter(EvaluationJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed. Current status: {job.status.value}"
        )
    
    # Get result
    result = db.query(EvaluationResult).filter(EvaluationResult.job_id == job_id).first()
    
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    return EvaluationResultResponse(
        job_id=result.job_id,
        status="completed",
        cv_match_rate=result.cv_match_rate,
        cv_feedback=result.cv_feedback,
        cv_parameter_scores=result.cv_parameter_scores,
        project_score=result.project_score,
        project_feedback=result.project_feedback,
        project_parameter_scores=result.project_parameter_scores,
        overall_summary=result.overall_summary,
        recommendation=result.recommendation,
        total_tokens_used=result.total_tokens_used,
        total_cost=result.total_cost,
        processing_time_seconds=result.processing_time_seconds,
        created_at=result.created_at,
        completed_at=job.completed_at
    )


@router.post("/evaluate/vector", response_model=EvaluationResultResponse, status_code=200)
def evaluate_with_vector_similarity(
    request: VectorEvaluationRequest,
    db: Session = Depends(get_db)
):
    """
    Evaluate CV using vector similarity matching (FAST - no LLM cost).
    
    This endpoint provides instant CV evaluation based on vector similarity between
    the job requirements and CV content. No LLM calls = faster and cheaper.
    
    - **job_requirement_id**: Job requirement UUID
    - **cv_document_id**: CV document UUID
    - **generate_llm_feedback**: Optional - generate detailed feedback using LLM (adds cost)
    
    Returns immediate results with similarity scores, matched skills, and recommendations.
    """
    try:
        # Verify job requirement exists
        job_req = db.query(JobRequirement).filter(
            JobRequirement.id == request.job_requirement_id
        ).first()
        
        if not job_req:
            raise HTTPException(
                status_code=404,
                detail=f"Job requirement {request.job_requirement_id} not found"
            )
        
        # Verify CV document exists
        cv_doc = db.query(Document).filter(
            Document.id == request.cv_document_id
        ).first()
        
        if not cv_doc:
            raise HTTPException(
                status_code=404,
                detail=f"CV document {request.cv_document_id} not found"
            )
        
        # Create evaluation job for tracking
        job_id = str(uuid.uuid4())
        job = EvaluationJob(
            id=job_id,
            cv_document_id=request.cv_document_id,
            project_document_id=None,  # No project for vector-only evaluation
            job_requirement_id=request.job_requirement_id,
            status=JobStatus.PROCESSING,
            progress_percentage=50.0,
            created_at=datetime.utcnow(),
            started_at=datetime.utcnow()
        )
        
        db.add(job)
        db.commit()
        
        # Perform vector similarity evaluation
        result_data = vector_evaluation_service.evaluate_cv_similarity(
            job_requirement_id=request.job_requirement_id,
            cv_document_id=request.cv_document_id,
            db=db,
            job_id=job_id
        )
        
        # Create evaluation result
        eval_result = EvaluationResult(
            job_id=job_id,
            cv_match_rate=result_data['cv_match_rate'],
            cv_feedback=f"Vector similarity score: {result_data['similarity_score']:.2%}. " +
                       f"Skills match: {result_data['skills_match_score']:.2%}. " +
                       f"Matched skills: {', '.join(result_data['matched_keywords'][:10])}.",
            recommendation=result_data['recommendation'],
            similarity_score=result_data['similarity_score'],
            skills_match_score=result_data['skills_match_score'],
            experience_match_score=result_data['experience_match_score'],
            matched_keywords=result_data['matched_keywords'],
            missing_requirements=result_data['missing_requirements'],
            processing_time_seconds=result_data['processing_time_seconds'],
            total_tokens_used=0,  # No LLM used
            total_cost=0.0,  # Free!
            created_at=datetime.utcnow()
        )
        
        db.add(eval_result)
        
        # Update job status
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.utcnow()
        job.progress_percentage = 100.0
        
        db.commit()
        db.refresh(eval_result)
        
        # Return result with vector evaluation details
        return EvaluationResultResponse(
            job_id=job_id,
            status="completed",
            cv_match_rate=eval_result.cv_match_rate,
            cv_feedback=eval_result.cv_feedback,
            cv_parameter_scores=None,
            project_score=None,
            project_feedback=None,
            project_parameter_scores=None,
            overall_summary=f"Vector-based evaluation completed. Overall similarity: {result_data['similarity_score']:.2%}",
            recommendation=eval_result.recommendation,
            # Vector evaluation details for frontend
            similarity_score=eval_result.similarity_score,
            skills_match_score=eval_result.skills_match_score,
            experience_match_score=eval_result.experience_match_score,
            matched_keywords=eval_result.matched_keywords,
            missing_requirements=eval_result.missing_requirements,
            # Metadata
            total_tokens_used=0,
            total_cost=0.0,
            processing_time_seconds=eval_result.processing_time_seconds,
            created_at=eval_result.created_at,
            completed_at=job.completed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        import logging
        logging.error(f"Vector evaluation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Vector evaluation failed: {str(e)}"
        )
