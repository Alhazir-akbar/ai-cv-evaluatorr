"""
Evaluation service for orchestrating CV and project evaluations.
"""
import json
from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.db.models import EvaluationJob, EvaluationResult, JobStatus, Document
from app.llm.client import llm_client
from app.llm.prompts import (
    build_cv_evaluation_prompt,
    build_project_evaluation_prompt,
    build_overall_summary_prompt
)


class EvaluationService:
    """Service for handling evaluation jobs."""
    
    @staticmethod
    async def evaluate_candidate(
        job_id: str,
        cv_document_id: str,
        project_document_id: str,
        job_description: str,
        case_study: str,
        cv_rubric: str,
        project_rubric: str,
        db: Session
    ) -> EvaluationResult:
        """
        Complete evaluation pipeline for a candidate.
        
        Args:
            job_id: Evaluation job ID
            cv_document_id: CV document ID
            project_document_id: Project document ID
            job_description: Job description text
            case_study: Case study brief
            cv_rubric: CV evaluation rubric
            project_rubric: Project evaluation rubric
            db: Database session
            
        Returns:
            EvaluationResult: Complete evaluation result
        """
        start_time = datetime.utcnow()
        
        # Get documents
        cv_doc = db.query(Document).filter(Document.id == cv_document_id).first()
        project_doc = db.query(Document).filter(Document.id == project_document_id).first()
        
        if not cv_doc or not project_doc:
            raise ValueError("CV or Project document not found")
        
        if not cv_doc.text_content or not project_doc.text_content:
            raise ValueError("Documents have not been processed for text extraction")
        
        # Initialize metrics
        total_tokens = 0
        total_cost = 0.0
        llm_responses = []
        
        # Step 1: Evaluate CV
        print("📋 Step 1: Evaluating CV...")
        cv_prompt = build_cv_evaluation_prompt(
            job_description=job_description,
            cv_text=cv_doc.text_content,
            cv_rubric=cv_rubric
        )
        
        cv_response = await llm_client.complete(cv_prompt)
        cv_evaluation = await llm_client.extract_json(cv_response["content"])
        
        total_tokens += cv_response["tokens_used"]
        total_cost += cv_response["cost"]
        llm_responses.append({
            "stage": "cv_evaluation",
            "provider": cv_response["provider"],
            "tokens": cv_response["tokens_used"],
            "cost": cv_response["cost"],
            "latency_ms": cv_response["latency_ms"]
        })
        
        # Step 2: Evaluate Project
        print("🔧 Step 2: Evaluating Project...")
        project_prompt = build_project_evaluation_prompt(
            case_study=case_study,
            project_text=project_doc.text_content,
            project_rubric=project_rubric
        )
        
        project_response = await llm_client.complete(project_prompt)
        project_evaluation = await llm_client.extract_json(project_response["content"])
        
        total_tokens += project_response["tokens_used"]
        total_cost += project_response["cost"]
        llm_responses.append({
            "stage": "project_evaluation",
            "provider": project_response["provider"],
            "tokens": project_response["tokens_used"],
            "cost": project_response["cost"],
            "latency_ms": project_response["latency_ms"]
        })
        
        # Step 3: Generate Overall Summary
        print("📊 Step 3: Generating Overall Summary...")
        summary_prompt = build_overall_summary_prompt(
            cv_evaluation=cv_evaluation,
            project_evaluation=project_evaluation
        )
        
        summary_response = await llm_client.complete(summary_prompt)
        overall_summary = await llm_client.extract_json(summary_response["content"])
        
        total_tokens += summary_response["tokens_used"]
        total_cost += summary_response["cost"]
        llm_responses.append({
            "stage": "overall_summary",
            "provider": summary_response["provider"],
            "tokens": summary_response["tokens_used"],
            "cost": summary_response["cost"],
            "latency_ms": summary_response["latency_ms"]
        })
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Create evaluation result
        # Use provided job_id or generate one if not provided (backward compatibility)
        result_job_id = job_id if job_id else f"eval_{cv_document_id[:8]}_{project_document_id[:8]}"
        
        result = EvaluationResult(
            job_id=job_id,
            cv_match_rate=cv_evaluation.get("cv_match_rate"),
            cv_feedback=cv_evaluation.get("cv_feedback"),
            cv_parameter_scores=cv_evaluation.get("parameter_scores"),
            project_score=project_evaluation.get("project_score"),
            project_feedback=project_evaluation.get("project_feedback"),
            project_parameter_scores=project_evaluation.get("parameter_scores"),
            overall_summary=overall_summary.get("overall_summary"),
            recommendation=overall_summary.get("recommendation"),
            llm_raw_responses=llm_responses,
            rag_contexts={
                "job_description": job_description,
                "case_study": case_study,
                "cv_rubric": cv_rubric,
                "project_rubric": project_rubric
            },
            total_tokens_used=total_tokens,
            total_cost=total_cost,
            processing_time_seconds=processing_time
        )
        
        db.add(result)
        db.commit()
        db.refresh(result)
        
        print(f" Evaluation complete! Total cost: ${total_cost:.4f}, Time: {processing_time:.1f}s")
        
        return result
