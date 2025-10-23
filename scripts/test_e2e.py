"""
End-to-end test script for CV Screening system.
Tests the complete flow: upload -> evaluate -> get results
"""
import sys
import time
import requests
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_URL = "http://localhost:8000/api/v1"


def create_test_pdf(filename: str, content: str):
    """Create a simple test PDF file."""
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
/F1 12 Tf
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
    
    with open(filename, 'wb') as f:
        f.write(pdf_content.encode())


def main():
    """Run end-to-end test."""
    print("=" * 60)
    print("🚀 CV Screening System - End-to-End Test")
    print("=" * 60)
    
    # Step 1: Create test PDF files
    print("\n📄 Step 1: Creating test PDF files...")
    
    cv_content = """
    John Doe - Senior Backend Engineer
    
    EXPERIENCE:
    - 5 years of Python development
    - Expert in FastAPI and Django
    - Strong PostgreSQL and Redis skills
    - Experience with Docker and Kubernetes
    - Built scalable microservices
    
    EDUCATION:
    - BS Computer Science, MIT
    
    SKILLS:
    - Python, FastAPI, Django, Flask
    - PostgreSQL, Redis, MongoDB
    - Docker, Kubernetes, AWS
    - Celery, RabbitMQ
    - RESTful APIs, GraphQL
    """
    
    project_content = """
    Document Processing API Project
    
    OVERVIEW:
    Built a complete REST API for document processing using FastAPI.
    
    FEATURES:
    - PDF upload and storage
    - Text extraction from PDFs
    - PostgreSQL database with SQLAlchemy
    - Async endpoints with proper error handling
    - Docker containerization
    - Comprehensive unit tests
    
    TECH STACK:
    - FastAPI for web framework
    - PostgreSQL for database
    - pdfplumber for PDF parsing
    - pytest for testing
    - Docker for deployment
    
    CODE QUALITY:
    - Well-structured codebase
    - Type hints throughout
    - Comprehensive error handling
    - 80% test coverage
    """
    
    create_test_pdf("test_cv.pdf", cv_content)
    create_test_pdf("test_project.pdf", project_content)
    print(" Test PDFs created")
    
    # Step 2: Upload CV
    print("\n📤 Step 2: Uploading CV...")
    with open("test_cv.pdf", "rb") as f:
        files = {"file": ("test_cv.pdf", f, "application/pdf")}
        response = requests.post(f"{BASE_URL}/upload/cv", files=files)
    
    if response.status_code != 201:
        print(f"❌ CV upload failed: {response.status_code}")
        print(response.text)
        return
    
    cv_data = response.json()
    cv_id = cv_data["document_id"]
    print(f" CV uploaded successfully")
    print(f"   Document ID: {cv_id}")
    print(f"   File size: {cv_data['file_size']} bytes")
    
    # Step 3: Upload Project
    print("\n📤 Step 3: Uploading Project...")
    with open("test_project.pdf", "rb") as f:
        files = {"file": ("test_project.pdf", f, "application/pdf")}
        response = requests.post(f"{BASE_URL}/upload/project", files=files)
    
    if response.status_code != 201:
        print(f"❌ Project upload failed: {response.status_code}")
        print(response.text)
        return
    
    project_data = response.json()
    project_id = project_data["document_id"]
    print(f" Project uploaded successfully")
    print(f"   Document ID: {project_id}")
    print(f"   File size: {project_data['file_size']} bytes")
    
    # Step 4: List documents
    print("\n📋 Step 4: Listing documents...")
    response = requests.get(f"{BASE_URL}/documents")
    if response.status_code == 200:
        docs = response.json()
        print(f" Found {len(docs)} documents in database")
    
    # Step 5: Get CV details
    print("\n🔍 Step 5: Getting CV details...")
    response = requests.get(f"{BASE_URL}/documents/{cv_id}")
    if response.status_code == 200:
        cv_details = response.json()
        print(f" CV details retrieved")
        print(f"   Text extracted: {len(cv_details.get('text_content', ''))} characters")
        print(f"   Pages: {cv_details.get('page_count', 'N/A')}")
    
    # Step 6: Create evaluation job
    print("\n⚙️  Step 6: Creating evaluation job...")
    eval_request = {
        "cv_document_id": cv_id,
        "project_document_id": project_id
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=eval_request)
    
    if response.status_code != 202:
        print(f"❌ Evaluation job creation failed: {response.status_code}")
        print(response.text)
        return
    
    job_data = response.json()
    job_id = job_data["job_id"]
    print(f" Evaluation job created")
    print(f"   Job ID: {job_id}")
    print(f"   Status: {job_data['status']}")
    
    # Step 7: Check job status
    print("\n📊 Step 7: Checking job status...")
    for i in range(5):
        time.sleep(2)
        response = requests.get(f"{BASE_URL}/evaluate/{job_id}/status")
        if response.status_code == 200:
            status_data = response.json()
            status = status_data["status"]
            progress = status_data.get("progress_percentage", 0)
            print(f"   Attempt {i+1}: Status = {status}, Progress = {progress}%")
            
            if status == "completed":
                print(" Job completed!")
                break
            elif status == "failed":
                print(f"❌ Job failed: {status_data.get('error_message')}")
                break
        else:
            print(f"  Failed to get status: {response.status_code}")
    
    # Step 8: Get results (if completed)
    print("\n📈 Step 8: Attempting to get results...")
    response = requests.get(f"{BASE_URL}/evaluate/{job_id}/result")
    
    if response.status_code == 200:
        result_data = response.json()
        print(" Evaluation results retrieved!")
        print(f"\n   CV Match Rate: {result_data.get('cv_match_rate', 'N/A')}%")
        print(f"   Project Score: {result_data.get('project_score', 'N/A')}%")
        print(f"   Recommendation: {result_data.get('recommendation', 'N/A')}")
        print(f"   Total Cost: ${result_data.get('total_cost', 0):.4f}")
        print(f"   Processing Time: {result_data.get('processing_time_seconds', 0):.1f}s")
        
        if result_data.get('cv_feedback'):
            print(f"\n   CV Feedback Preview:")
            print(f"   {result_data['cv_feedback'][:200]}...")
    else:
        print(f"  Results not available yet (Status: {response.status_code})")
        print("   Note: Job needs Celery worker running to complete")
        print("   This is expected if Celery worker is not started")
    
    # Cleanup
    print("\n🧹 Cleanup: Deleting test files...")
    import os
    os.remove("test_cv.pdf")
    os.remove("test_project.pdf")
    print(" Test files deleted")
    
    print("\n" + "=" * 60)
    print(" End-to-End Test Complete!")
    print("=" * 60)
    print("\n📝 Summary:")
    print(f"   - CV uploaded: {cv_id[:8]}...")
    print(f"   - Project uploaded: {project_id[:8]}...")
    print(f"   - Evaluation job: {job_id[:8]}...")
    print(f"\n💡 To see full evaluation results, start Celery worker:")
    print("   celery -A app.workers.celery_app worker --loglevel=info")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during test: {str(e)}")
        import traceback
        traceback.print_exc()
