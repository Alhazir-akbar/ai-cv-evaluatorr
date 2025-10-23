"""
Vector-based evaluation service for CV matching using similarity scores.
"""
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from sqlalchemy.orm import Session
import logging

from app.db.models import Document, JobRequirement, EvaluationResult
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


class VectorEvaluationService:
    """Service for vector-based CV evaluation."""
    
    def evaluate_cv_similarity(
        self,
        job_requirement_id: str,
        cv_document_id: str,
        db: Session,
        job_id: Optional[str] = None
    ) -> Dict:
        """
        Evaluate CV against job requirement using vector similarity.
        
        Args:
            job_requirement_id: Job requirement UUID
            cv_document_id: CV document UUID
            db: Database session
            job_id: Evaluation job ID (optional)
            
        Returns:
            Dictionary with evaluation results
        """
        start_time = datetime.utcnow()
        
        try:
            # 1. Load job requirement
            job_req = db.query(JobRequirement).filter(
                JobRequirement.id == job_requirement_id
            ).first()
            
            if not job_req:
                raise ValueError(f"Job requirement {job_requirement_id} not found")
            
            if not job_req.embedding_json:
                raise ValueError(f"Job requirement {job_requirement_id} has no embedding")
            
            # 2. Load CV document
            cv_doc = db.query(Document).filter(Document.id == cv_document_id).first()
            
            if not cv_doc:
                raise ValueError(f"CV document {cv_document_id} not found")
            
            if not cv_doc.text_content:
                raise ValueError(f"CV document {cv_document_id} has no text content")
            
            # 3. Generate/retrieve CV embedding
            if not cv_doc.embedding_json:
                logger.info(f"Generating embedding for CV document: {cv_document_id}")
                cv_embedding = embedding_service.generate_embedding(cv_doc.text_content)
                cv_doc.embedding_json = cv_embedding
                db.commit()
            else:
                cv_embedding = cv_doc.embedding_json
            
            # 4. Calculate overall similarity
            logger.info("Calculating overall similarity...")
            overall_similarity = embedding_service.calculate_cosine_similarity(
                job_req.embedding_json,
                cv_embedding
            )
            
            # 5. Calculate skills match
            logger.info("Calculating skills match...")
            skills_match, matched_skills, missing_skills = self._calculate_skills_match(
                job_req.required_skills or [],
                cv_doc.text_content
            )
            
            # 6. Calculate experience match
            logger.info("Calculating experience match...")
            experience_match = self._calculate_experience_match(
                job_req.experience_level,
                cv_doc.text_content
            )
            
            # 7. Extract matched keywords
            logger.info("Extracting keywords...")
            matched_keywords = self._extract_matched_keywords(
                job_req.description,
                cv_doc.text_content
            )
            
            # 8. Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 9. Prepare result
            result = {
                "similarity_score": round(overall_similarity, 4),
                "skills_match_score": round(skills_match, 4),
                "experience_match_score": round(experience_match, 4),
                "matched_keywords": matched_skills,
                "missing_requirements": missing_skills,
                "all_matched_keywords": matched_keywords[:20],  # Top 20 keywords
                "processing_time_seconds": round(processing_time, 2),
                "cv_match_rate": round(overall_similarity * 100, 2),  # Convert to percentage for compatibility
                "recommendation": self._determine_recommendation(overall_similarity, skills_match),
            }
            
            logger.info(f" Vector evaluation complete: similarity={overall_similarity:.4f}, skills={skills_match:.4f}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to evaluate CV similarity: {e}")
            raise
    
    def _calculate_skills_match(
        self,
        required_skills: List[str],
        cv_text: str
    ) -> Tuple[float, List[str], List[str]]:
        """
        Calculate how many required skills are present in CV.
        
        Args:
            required_skills: List of required skills
            cv_text: CV text content
            
        Returns:
            Tuple of (match_score, matched_skills, missing_skills)
        """
        if not required_skills:
            return 1.0, [], []
        
        cv_text_lower = cv_text.lower()
        matched = []
        missing = []
        
        for skill in required_skills:
            if not skill:
                continue
            
            skill_lower = skill.lower().strip()
            
            # Check for exact match or variations
            # e.g., "Python" matches "python", "Python 3", "Python programming"
            pattern = r'\b' + re.escape(skill_lower) + r'\b'
            
            if re.search(pattern, cv_text_lower):
                matched.append(skill)
            else:
                missing.append(skill)
        
        # Calculate match score
        total_skills = len(required_skills)
        matched_count = len(matched)
        
        if total_skills == 0:
            match_score = 1.0
        else:
            match_score = matched_count / total_skills
        
        logger.debug(f"Skills match: {matched_count}/{total_skills} = {match_score:.2f}")
        return match_score, matched, missing
    
    def _calculate_experience_match(
        self,
        required_experience: Optional[str],
        cv_text: str
    ) -> float:
        """
        Calculate experience level match.
        
        Args:
            required_experience: Required experience level (junior/mid/senior)
            cv_text: CV text content
            
        Returns:
            Match score (0-1)
        """
        if not required_experience:
            return 1.0
        
        cv_text_lower = cv_text.lower()
        
        # Experience level mapping
        experience_levels = {
            "junior": 0,
            "entry": 0,
            "mid": 1,
            "intermediate": 1,
            "senior": 2,
            "lead": 3,
            "principal": 3,
            "staff": 3
        }
        
        required_level = experience_levels.get(required_experience.lower(), 1)
        
        # Extract years of experience from CV
        years_matches = re.findall(r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?experience', cv_text_lower)
        
        if years_matches:
            max_years = max([int(y) for y in years_matches])
            
            # Map years to level
            if max_years >= 7:
                cv_level = 3  # Senior/Lead
            elif max_years >= 4:
                cv_level = 2  # Senior
            elif max_years >= 2:
                cv_level = 1  # Mid
            else:
                cv_level = 0  # Junior
            
            # Calculate match score
            level_diff = abs(cv_level - required_level)
            
            if level_diff == 0:
                score = 1.0  # Perfect match
            elif level_diff == 1:
                score = 0.7  # Close match
            elif level_diff == 2:
                score = 0.4  # Partial match
            else:
                score = 0.2  # Poor match
            
            logger.debug(f"Experience match: required={required_level}, cv={cv_level}, score={score:.2f}")
            return score
        
        # If no years found, check for experience level keywords
        experience_keywords = {
            "junior": ["junior", "entry", "graduate", "intern"],
            "mid": ["mid-level", "intermediate", "experienced"],
            "senior": ["senior", "lead", "principal", "staff", "architect"]
        }
        
        found_level = None
        for level, keywords in experience_keywords.items():
            for keyword in keywords:
                if keyword in cv_text_lower:
                    found_level = level
                    break
            if found_level:
                break
        
        if found_level:
            found_level_num = experience_levels.get(found_level, 1)
            level_diff = abs(found_level_num - required_level)
            
            if level_diff == 0:
                return 1.0
            elif level_diff == 1:
                return 0.7
            else:
                return 0.4
        
        # Default: assume moderate match if no experience info found
        return 0.5
    
    def _extract_matched_keywords(
        self,
        job_description: str,
        cv_text: str,
        min_length: int = 3
    ) -> List[str]:
        """
        Extract keywords from job description that appear in CV.
        
        Args:
            job_description: Job description text
            cv_text: CV text content
            min_length: Minimum keyword length
            
        Returns:
            List of matched keywords
        """
        # Extract words from job description (remove common stop words)
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
        }
        
        # Extract words from job description
        job_words = re.findall(r'\b[a-zA-Z]{' + str(min_length) + r',}\b', job_description.lower())
        job_words = [w for w in job_words if w not in stop_words]
        
        # Count frequency
        word_freq = {}
        for word in job_words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Find words that appear in CV
        cv_text_lower = cv_text.lower()
        matched = []
        
        for word, freq in sorted(word_freq.items(), key=lambda x: x[1], reverse=True):
            if re.search(r'\b' + re.escape(word) + r'\b', cv_text_lower):
                matched.append(word)
        
        return matched[:30]  # Return top 30 matched keywords
    
    def _determine_recommendation(
        self,
        overall_similarity: float,
        skills_match: float
    ) -> str:
        """
        Determine hiring recommendation based on scores.
        
        Args:
            overall_similarity: Overall similarity score (0-1)
            skills_match: Skills match score (0-1)
            
        Returns:
            Recommendation string
        """
        # Calculate weighted score (give more weight to skills match as it's more reliable)
        weighted_score = (overall_similarity * 0.3) + (skills_match * 0.7)
        
        # Adjusted thresholds for realistic vector matching
        # Note: Vector similarity between job desc and full CV is naturally lower (0.2-0.4 is common)
        # We rely more heavily on skills matching
        if weighted_score >= 0.70 and skills_match >= 0.8:
            return "strong_match"
        elif weighted_score >= 0.55:
            return "good_match"
        elif weighted_score >= 0.40:
            return "moderate_match"
        elif weighted_score >= 0.25:
            return "weak_match"
        else:
            return "poor_match"


# Singleton instance
vector_evaluation_service = VectorEvaluationService()
