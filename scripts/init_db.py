"""
Database initialization script.
Creates all tables defined in models.
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import inspect
from app.db.database import engine, Base
from app.db.models import Document, EvaluationJob, EvaluationResult, ReferenceDocument


def init_database():
    """Initialize database by creating all tables."""
    print("=" * 60)
    print("Database Initialization")
    print("=" * 60)
    
    print(f"\nDatabase URL: {engine.url}")
    
    # Test connection
    try:
        with engine.connect() as conn:
            print(" Database connection successful!")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        sys.exit(1)
    
    # Create all tables
    print("\nCreating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print(" All tables created successfully!")
    except Exception as e:
        print(f"❌ Failed to create tables: {e}")
        sys.exit(1)
    
    # List created tables
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    print(f"\n📊 Created {len(tables)} tables:")
    for table in tables:
        columns = inspector.get_columns(table)
        print(f"  - {table} ({len(columns)} columns)")
    
    print("\n" + "=" * 60)
    print(" Database initialization complete!")
    print("=" * 60)


if __name__ == "__main__":
    init_database()
