"""
Job requirement service for managing job postings with vector embeddings.
"""
import uuid
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import and_
import logging

from app.db.models import JobRequirement
from app.schemas.job_requirement import JobRequirementCreate, JobRequirementUpdate
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


class JobRequirementService:
    """Service for managing job requirements."""
    
    def create_job_requirement(
        self,
        data: JobRequirementCreate,
        db: Session
    ) -> JobRequirement:
        """
        Create a new job requirement with embedding.
        
        Args:
            data: Job requirement creation data
            db: Database session
            
        Returns:
            Created JobRequirement instance
        """
        try:
            # Combine text for embedding generation
            text_parts = [
                data.title,
                data.description
            ]
            
            if data.required_skills:
                skills_text = ", ".join(data.required_skills)
                text_parts.append(f"Required skills: {skills_text}")
            
            if data.experience_level:
                text_parts.append(f"Experience level: {data.experience_level}")
            
            if data.additional_requirements:
                text_parts.append(data.additional_requirements)
            
            text_for_embedding = "\n".join(text_parts)
            
            # Generate embedding
            logger.info(f"Generating embedding for job requirement: {data.title}")
            embedding = embedding_service.generate_embedding(text_for_embedding)
            
            # Create job requirement
            job_req = JobRequirement(
                id=str(uuid.uuid4()),
                title=data.title,
                description=data.description,
                required_skills=data.required_skills or [],
                experience_level=data.experience_level,
                additional_requirements=data.additional_requirements,
                text_for_embedding=text_for_embedding,
                embedding_json=embedding,
                created_by=data.created_by,
                is_active=1,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.add(job_req)
            db.commit()
            db.refresh(job_req)
            
            logger.info(f" Created job requirement: {job_req.id} - {job_req.title}")
            return job_req
            
        except Exception as e:
            logger.error(f"Failed to create job requirement: {e}")
            db.rollback()
            raise
    
    def get_job_requirement(
        self,
        job_requirement_id: str,
        db: Session
    ) -> Optional[JobRequirement]:
        """
        Get a job requirement by ID.
        
        Args:
            job_requirement_id: Job requirement UUID
            db: Database session
            
        Returns:
            JobRequirement instance or None
        """
        return db.query(JobRequirement).filter(
            JobRequirement.id == job_requirement_id
        ).first()
    
    def list_job_requirements(
        self,
        db: Session,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> List[JobRequirement]:
        """
        List job requirements.
        
        Args:
            db: Database session
            active_only: Only return active job requirements
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of JobRequirement instances
        """
        query = db.query(JobRequirement)
        
        if active_only:
            query = query.filter(JobRequirement.is_active == 1)
        
        query = query.order_by(JobRequirement.created_at.desc())
        query = query.offset(skip).limit(limit)
        
        return query.all()
    
    def update_job_requirement(
        self,
        job_requirement_id: str,
        data: JobRequirementUpdate,
        db: Session
    ) -> Optional[JobRequirement]:
        """
        Update a job requirement.
        
        Args:
            job_requirement_id: Job requirement UUID
            data: Update data
            db: Database session
            
        Returns:
            Updated JobRequirement instance or None
        """
        try:
            job_req = self.get_job_requirement(job_requirement_id, db)
            
            if not job_req:
                return None
            
            # Track if we need to regenerate embedding
            regenerate_embedding = False
            
            # Update fields
            if data.title is not None:
                job_req.title = data.title
                regenerate_embedding = True
            
            if data.description is not None:
                job_req.description = data.description
                regenerate_embedding = True
            
            if data.required_skills is not None:
                job_req.required_skills = data.required_skills
                regenerate_embedding = True
            
            if data.experience_level is not None:
                job_req.experience_level = data.experience_level
                regenerate_embedding = True
            
            if data.additional_requirements is not None:
                job_req.additional_requirements = data.additional_requirements
                regenerate_embedding = True
            
            if data.is_active is not None:
                job_req.is_active = 1 if data.is_active else 0
            
            # Regenerate embedding if content changed
            if regenerate_embedding:
                text_parts = [
                    job_req.title,
                    job_req.description
                ]
                
                if job_req.required_skills:
                    skills_text = ", ".join(job_req.required_skills)
                    text_parts.append(f"Required skills: {skills_text}")
                
                if job_req.experience_level:
                    text_parts.append(f"Experience level: {job_req.experience_level}")
                
                if job_req.additional_requirements:
                    text_parts.append(job_req.additional_requirements)
                
                text_for_embedding = "\n".join(text_parts)
                
                logger.info(f"Regenerating embedding for job requirement: {job_req.id}")
                embedding = embedding_service.generate_embedding(text_for_embedding)
                
                job_req.text_for_embedding = text_for_embedding
                job_req.embedding_json = embedding
            
            job_req.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(job_req)
            
            logger.info(f" Updated job requirement: {job_req.id}")
            return job_req
            
        except Exception as e:
            logger.error(f"Failed to update job requirement: {e}")
            db.rollback()
            raise
    
    def delete_job_requirement(
        self,
        job_requirement_id: str,
        db: Session,
        soft_delete: bool = True
    ) -> bool:
        """
        Delete a job requirement.
        
        Args:
            job_requirement_id: Job requirement UUID
            db: Database session
            soft_delete: If True, set is_active=0 instead of deleting
            
        Returns:
            True if deleted, False if not found
        """
        try:
            job_req = self.get_job_requirement(job_requirement_id, db)
            
            if not job_req:
                return False
            
            if soft_delete:
                job_req.is_active = 0
                job_req.updated_at = datetime.utcnow()
                db.commit()
                logger.info(f" Soft-deleted job requirement: {job_req.id}")
            else:
                db.delete(job_req)
                db.commit()
                logger.info(f" Hard-deleted job requirement: {job_requirement_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete job requirement: {e}")
            db.rollback()
            raise
    
    def search_similar_jobs(
        self,
        query_text: str,
        db: Session,
        top_k: int = 5
    ) -> List[tuple[JobRequirement, float]]:
        """
        Search for similar job requirements using vector similarity.
        
        Args:
            query_text: Query text (e.g., CV text)
            db: Database session
            top_k: Number of top matches to return
            
        Returns:
            List of (JobRequirement, similarity_score) tuples
        """
        try:
            # Generate query embedding
            query_embedding = embedding_service.generate_embedding(query_text)
            
            # Get all active job requirements with embeddings
            job_reqs = db.query(JobRequirement).filter(
                and_(
                    JobRequirement.is_active == 1,
                    JobRequirement.embedding_json.isnot(None)
                )
            ).all()
            
            if not job_reqs:
                logger.warning("No active job requirements with embeddings found")
                return []
            
            # Calculate similarities
            similarities = []
            for job_req in job_reqs:
                if job_req.embedding_json:
                    similarity = embedding_service.calculate_cosine_similarity(
                        query_embedding,
                        job_req.embedding_json
                    )
                    similarities.append((job_req, similarity))
            
            # Sort by similarity (descending) and return top-k
            similarities.sort(key=lambda x: x[1], reverse=True)
            top_matches = similarities[:top_k]
            
            logger.info(f"Found {len(top_matches)} similar job requirements")
            return top_matches
            
        except Exception as e:
            logger.error(f"Failed to search similar jobs: {e}")
            raise
    
    def count_job_requirements(self, db: Session, active_only: bool = True) -> int:
        """
        Count total job requirements.
        
        Args:
            db: Database session
            active_only: Only count active job requirements
            
        Returns:
            Total count
        """
        query = db.query(JobRequirement)
        
        if active_only:
            query = query.filter(JobRequirement.is_active == 1)
        
        return query.count()


# Singleton instance
job_requirement_service = JobRequirementService()
