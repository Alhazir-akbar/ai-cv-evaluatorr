"""
Migration script to add vector matching capabilities.
Adds job_requirements table and updates existing tables with embedding fields.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.db.database import engine, Base
from app.db.models import JobRequirement, Document, EvaluationJob, EvaluationResult
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_migration():
    """
    Run migration to add vector matching tables and columns.
    """
    logger.info("Starting migration: Add vector matching capabilities")
    
    with engine.connect() as conn:
        try:
            # Create job_requirements table
            logger.info("Creating job_requirements table...")
            Base.metadata.tables['job_requirements'].create(engine, checkfirst=True)
            logger.info(" job_requirements table created")
            
            # Add embedding_json to documents table (if not exists)
            logger.info("Adding embedding_json column to documents table...")
            try:
                conn.execute(text(
                    "ALTER TABLE documents ADD COLUMN embedding_json JSON"
                ))
                conn.commit()
                logger.info(" embedding_json column added to documents")
            except Exception as e:
                conn.rollback()  # Rollback failed transaction
                if "already exists" in str(e) or "duplicate column" in str(e).lower():
                    logger.info("  embedding_json column already exists in documents")
                else:
                    raise
            
            # Add job_requirement_id to evaluation_jobs table
            logger.info("Adding job_requirement_id column to evaluation_jobs table...")
            try:
                conn.execute(text(
                    "ALTER TABLE evaluation_jobs ADD COLUMN job_requirement_id VARCHAR(36)"
                ))
                conn.commit()
                logger.info(" job_requirement_id column added to evaluation_jobs")
            except Exception as e:
                conn.rollback()  # Rollback failed transaction
                if "already exists" in str(e) or "duplicate column" in str(e).lower():
                    logger.info("  job_requirement_id column already exists in evaluation_jobs")
                else:
                    raise
            
            # Make project_document_id nullable in evaluation_jobs
            logger.info("Making project_document_id nullable in evaluation_jobs...")
            try:
                # SQLite doesn't support ALTER COLUMN, but our model already has it as nullable
                logger.info("  Skipping project_document_id modification (requires table recreation for SQLite)")
            except Exception as e:
                logger.error(f"Error modifying project_document_id: {e}")
            
            # Add vector similarity fields to evaluation_results table
            logger.info("Adding vector similarity columns to evaluation_results table...")
            similarity_columns = [
                ("similarity_score", "FLOAT"),
                ("skills_match_score", "FLOAT"),
                ("experience_match_score", "FLOAT"),
                ("matched_keywords", "JSON"),
                ("missing_requirements", "JSON")
            ]
            
            for col_name, col_type in similarity_columns:
                try:
                    conn.execute(text(
                        f"ALTER TABLE evaluation_results ADD COLUMN {col_name} {col_type}"
                    ))
                    conn.commit()
                    logger.info(f" {col_name} column added to evaluation_results")
                except Exception as e:
                    conn.rollback()  # Rollback failed transaction
                    if "already exists" in str(e) or "duplicate column" in str(e).lower():
                        logger.info(f"  {col_name} column already exists in evaluation_results")
                    else:
                        raise
            
            logger.info("\n Migration completed successfully!")
            logger.info("\nNew capabilities added:")
            logger.info("  - Job requirements table for storing criteria")
            logger.info("  - Embedding fields for vector similarity matching")
            logger.info("  - Similarity score fields for evaluation results")
            
        except Exception as e:
            logger.error(f"\n❌ Migration failed: {e}")
            raise


def rollback_migration():
    """
    Rollback migration (for development/testing only).
    """
    logger.warning("Rolling back migration: Remove vector matching capabilities")
    
    with engine.connect() as conn:
        try:
            # Drop columns from evaluation_results
            logger.info("Removing vector similarity columns from evaluation_results...")
            # Note: SQLite doesn't support DROP COLUMN easily
            logger.warning("  Manual rollback required for SQLite")
            
            # Drop job_requirements table
            logger.info("Dropping job_requirements table...")
            conn.execute(text("DROP TABLE IF EXISTS job_requirements"))
            conn.commit()
            logger.info(" job_requirements table dropped")
            
            logger.info("\n Rollback completed")
            
        except Exception as e:
            logger.error(f"\n❌ Rollback failed: {e}")
            raise


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Database migration for vector matching")
    parser.add_argument("--rollback", action="store_true", help="Rollback the migration")
    args = parser.parse_args()
    
    if args.rollback:
        rollback_migration()
    else:
        run_migration()
