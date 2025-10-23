"""
Job requirements API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
import logging

from app.db.database import get_db
from app.schemas.job_requirement import (
    JobRequirementCreate,
    JobRequirementUpdate,
    JobRequirementResponse,
    JobRequirementListResponse
)
from app.services.job_requirement_service import job_requirement_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/job-requirements", response_model=JobRequirementResponse, status_code=201)
def create_job_requirement(
    data: JobRequirementCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new job requirement with automatic embedding generation.
    
    - **title**: Job title (required)
    - **description**: Detailed job description (required)
    - **required_skills**: List of required skills (optional)
    - **experience_level**: Experience level: junior, mid, or senior (optional)
    - **additional_requirements**: Additional notes (optional)
    
    The system will automatically generate a vector embedding for similarity matching.
    """
    try:
        job_req = job_requirement_service.create_job_requirement(data, db)
        
        # Add has_embedding flag
        response = JobRequirementResponse.from_orm(job_req)
        response.has_embedding = job_req.embedding_json is not None
        
        return response
        
    except Exception as e:
        logger.error(f"Failed to create job requirement: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create job requirement: {str(e)}")


@router.get("/job-requirements", response_model=JobRequirementListResponse)
def list_job_requirements(
    active_only: bool = Query(True, description="Only return active job requirements"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: Session = Depends(get_db)
):
    """
    List all job requirements.
    
    - **active_only**: Filter for active job requirements only (default: true)
    - **skip**: Pagination offset (default: 0)
    - **limit**: Pagination limit (default: 100, max: 1000)
    """
    try:
        job_reqs = job_requirement_service.list_job_requirements(db, active_only, skip, limit)
        total = job_requirement_service.count_job_requirements(db, active_only)
        
        # Add has_embedding flag to each item
        items = []
        for job_req in job_reqs:
            response = JobRequirementResponse.from_orm(job_req)
            response.has_embedding = job_req.embedding_json is not None
            items.append(response)
        
        return JobRequirementListResponse(
            total=total,
            items=items
        )
        
    except Exception as e:
        logger.error(f"Failed to list job requirements: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list job requirements: {str(e)}")


@router.get("/job-requirements/{job_requirement_id}", response_model=JobRequirementResponse)
def get_job_requirement(
    job_requirement_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a specific job requirement by ID.
    
    - **job_requirement_id**: Job requirement UUID
    """
    job_req = job_requirement_service.get_job_requirement(job_requirement_id, db)
    
    if not job_req:
        raise HTTPException(status_code=404, detail="Job requirement not found")
    
    response = JobRequirementResponse.from_orm(job_req)
    response.has_embedding = job_req.embedding_json is not None
    
    return response


@router.put("/job-requirements/{job_requirement_id}", response_model=JobRequirementResponse)
def update_job_requirement(
    job_requirement_id: str,
    data: JobRequirementUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a job requirement.
    
    - **job_requirement_id**: Job requirement UUID
    
    If any content field is updated, the embedding will be automatically regenerated.
    """
    try:
        job_req = job_requirement_service.update_job_requirement(job_requirement_id, data, db)
        
        if not job_req:
            raise HTTPException(status_code=404, detail="Job requirement not found")
        
        response = JobRequirementResponse.from_orm(job_req)
        response.has_embedding = job_req.embedding_json is not None
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update job requirement: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update job requirement: {str(e)}")


@router.delete("/job-requirements/{job_requirement_id}", status_code=204)
def delete_job_requirement(
    job_requirement_id: str,
    hard_delete: bool = Query(False, description="Permanently delete (default: soft delete)"),
    db: Session = Depends(get_db)
):
    """
    Delete a job requirement.
    
    - **job_requirement_id**: Job requirement UUID
    - **hard_delete**: If true, permanently delete; if false (default), soft delete by setting is_active=false
    """
    try:
        success = job_requirement_service.delete_job_requirement(
            job_requirement_id, 
            db, 
            soft_delete=not hard_delete
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Job requirement not found")
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete job requirement: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete job requirement: {str(e)}")
