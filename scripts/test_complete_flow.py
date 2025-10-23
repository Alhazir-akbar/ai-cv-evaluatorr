"""
Test complete evaluation flow including Celery worker.
This script tests the ENTIRE pipeline end-to-end.
"""
import sys
import time
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_URL = "http://localhost:8000/api/v1"
CV_PATH = "/home/enigma/github/ruang-ai-project/cv-screening/static/pdf/Resume_Alhazirakbar Oktober_2025_ID.pdf"


def create_test_project_pdf():
    """Create a test project PDF."""
    pdf_path = "/tmp/test_project.pdf"
    
    content = """Document Processing API - Technical Project

PROJECT OVERVIEW:
Built a comprehensive REST API for document management using FastAPI and PostgreSQL.

TECHNICAL IMPLEMENTATION:
- FastAPI for async API endpoints
- PostgreSQL database with SQLAlchemy ORM
- PDF text extraction with pdfplumber
- Celery for background task processing
- Redis for caching and task queue
- Docker for containerization

CODE QUALITY:
- Type hints throughout
- Comprehensive error handling
- Unit and integration tests
- API documentation with OpenAPI/Swagger

RESULTS:
- Successfully processes 100+ documents/day
- 99.9% uptime
- Clean, maintainable codebase
"""
    
    pdf_content = f"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj
2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj
3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
/Resources <<
/Font <<
/F1 <<
/Type /Font
/Subtype /Type1
/BaseFont /Helvetica
>>
>>
>>
>>
endobj
4 0 obj
<<
/Length {len(content) + 30}
>>
stream
BT
/F1 10 Tf
50 700 Td
({content}) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000317 00000 n
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
410
%%EOF"""
    
    with open(pdf_path, 'wb') as f:
        f.write(pdf_content.encode())
    
    return pdf_path


def test_complete_flow():
    """Test complete evaluation flow."""
    print("=" * 70)
    print("🧪 TESTING COMPLETE EVALUATION FLOW")
    print("=" * 70)
    
    # Step 1: Upload CV
    print("\n📤 Step 1: Uploading CV...")
    
    if not Path(CV_PATH).exists():
        print(f"❌ CV file not found: {CV_PATH}")
        return False
    
    with open(CV_PATH, 'rb') as f:
        files = {"file": (Path(CV_PATH).name, f, "application/pdf")}
        response = requests.post(f"{BASE_URL}/upload/cv", files=files)
    
    if response.status_code != 201:
        print(f"❌ CV upload failed: {response.status_code}")
        print(response.text)
        return False
    
    cv_data = response.json()
    cv_id = cv_data["document_id"]
    print(f" CV uploaded: {cv_id}")
    
    # Step 2: Upload Project
    print("\n📤 Step 2: Uploading Project...")
    project_path = create_test_project_pdf()
    
    with open(project_path, 'rb') as f:
        files = {"file": ("project.pdf", f, "application/pdf")}
        response = requests.post(f"{BASE_URL}/upload/project", files=files)
    
    if response.status_code != 201:
        print(f"❌ Project upload failed: {response.status_code}")
        print(response.text)
        return False
    
    project_data = response.json()
    project_id = project_data["document_id"]
    print(f" Project uploaded: {project_id}")
    
    # Step 3: Create Evaluation Job
    print("\n⚙️  Step 3: Creating evaluation job...")
    eval_request = {
        "cv_document_id": cv_id,
        "project_document_id": project_id
    }
    
    response = requests.post(f"{BASE_URL}/evaluate", json=eval_request)
    
    if response.status_code != 202:
        print(f"❌ Job creation failed: {response.status_code}")
        print(response.text)
        return False
    
    job_data = response.json()
    job_id = job_data["job_id"]
    print(f" Job created: {job_id}")
    print(f"   Status: {job_data['status']}")
    
    # Step 4: Check Celery Worker Status
    print("\n🔍 Step 4: Checking Celery worker...")
    import subprocess
    celery_check = subprocess.run(
        ["ps", "aux"],
        capture_output=True,
        text=True
    )
    
    if "celery" in celery_check.stdout and "worker" in celery_check.stdout:
        print(" Celery worker is RUNNING")
    else:
        print("  Celery worker is NOT RUNNING")
        print("\n💡 To start Celery worker, run:")
        print("   celery -A app.workers.celery_app worker --loglevel=info")
        print("\nℹ️  Job will remain 'pending' until worker is started")
    
    # Step 5: Monitor Job Status
    print("\n📊 Step 5: Monitoring job status...")
    
    max_attempts = 60  # 60 seconds max
    for attempt in range(max_attempts):
        time.sleep(1)
        
        response = requests.get(f"{BASE_URL}/evaluate/{job_id}/status")
        if response.status_code != 200:
            print(f"❌ Status check failed: {response.status_code}")
            break
        
        status_data = response.json()
        status = status_data["status"]
        progress = status_data.get("progress_percentage", 0)
        stage = status_data.get("current_stage", "unknown")
        
        if attempt % 5 == 0 or status in ["completed", "failed"]:
            print(f"   [{attempt+1}s] Status: {status} | Stage: {stage} | Progress: {progress}%")
        
        if status == "completed":
            print("\n Job COMPLETED!")
            
            # Step 6: Get Results
            print("\n📈 Step 6: Fetching evaluation results...")
            response = requests.get(f"{BASE_URL}/evaluate/{job_id}/result")
            
            if response.status_code == 200:
                result = response.json()
                
                print("\n" + "=" * 70)
                print("📊 EVALUATION RESULTS")
                print("=" * 70)
                
                print(f"\n🎯 CV Match Rate: {result.get('cv_match_rate', 'N/A')}%")
                print(f"🎯 Project Score: {result.get('project_score', 'N/A')}%")
                print(f"🎯 Recommendation: {result.get('recommendation', 'N/A')}")
                
                print(f"\n💰 Cost: ${result.get('total_cost', 0):.4f}")
                print(f"⏱️  Processing Time: {result.get('processing_time_seconds', 0):.1f}s")
                print(f"🔢 Total Tokens: {result.get('total_tokens_used', 0):,}")
                
                print("\n📝 CV Feedback (preview):")
                print(result.get('cv_feedback', 'N/A')[:200] + "...")
                
                print("\n📝 Project Feedback (preview):")
                print(result.get('project_feedback', 'N/A')[:200] + "...")
                
                print("\n📝 Overall Summary (preview):")
                print(result.get('overall_summary', 'N/A')[:200] + "...")
                
                print("\n" + "=" * 70)
                print(" COMPLETE FLOW TEST SUCCESSFUL!")
                print("=" * 70)
                
                return True
            else:
                print(f"❌ Failed to get results: {response.status_code}")
                print(response.text)
                return False
        
        elif status == "failed":
            error = status_data.get("error_message", "Unknown error")
            print(f"\n❌ Job FAILED: {error}")
            return False
    
    print("\n  Job timeout (still pending after 60s)")
    print("   This usually means Celery worker is not running")
    return False


def main():
    """Run complete flow test."""
    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 10 + "CV SCREENING - COMPLETE EVALUATION FLOW TEST" + " " * 14 + "║")
    print("╚" + "═" * 68 + "╝")
    print("\n  This test requires:")
    print("   1.  API server running (http://localhost:8000)")
    print("   2.  PostgreSQL running")
    print("   3.  Redis running")
    print("   4.   Celery worker running (CRITICAL!)")
    print("\nℹ️  If Celery worker is not running, job will stay 'pending'")
    print("\n" + "-" * 70 + "\n")
    
    success = test_complete_flow()
    
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n  Some tests failed or incomplete")
        print("\n💡 Common issues:")
        print("   1. Celery worker not running")
        print("   2. Redis connection issues")
        print("   3. LLM API keys not configured")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
