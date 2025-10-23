#!/bin/bash
# Quick test untuk evaluation flow dengan Celery worker running

echo "=========================================="
echo "🧪 QUICK EVALUATION TEST"
echo "=========================================="
echo ""

# Step 1: Upload CV
echo "📤 Step 1: Uploading CV..."
CV_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/upload/cv \
  -F "file=@/home/enigma/github/ruang-ai-project/cv-screening/static/pdf/Resume_Alhazirakbar Oktober_2025_ID.pdf")

CV_ID=$(echo $CV_RESPONSE | jq -r '.document_id')
echo " CV ID: $CV_ID"

# Step 2: Create simple project PDF
echo ""
echo "📄 Step 2: Creating test project..."
cat > /tmp/test_project.txt << 'EOF'
Document Processing API Project

Built a REST API using FastAPI for document management.

Technical Stack:
- FastAPI for async endpoints
- PostgreSQL with SQLAlchemy
- PDF parsing with pdfplumber
- Celery for background tasks
- Docker deployment

Features:
- Document upload and storage
- Text extraction from PDFs
- RESTful API design
- Comprehensive error handling
- Unit and integration tests

Results:
- Production-ready code
- Clean architecture
- Full API documentation
EOF

# Convert to simple PDF
python3 << 'PYSCRIPT'
from pathlib import Path
content = Path("/tmp/test_project.txt").read_text()
pdf_content = f"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>endobj
4 0 obj<</Length {len(content)+30}>>stream
BT/F1 10 Tf 50 700 Td({content})Tj ET
endstream endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000317 00000 n
trailer<</Size 5/Root 1 0 R>>startxref
410
%%EOF"""
Path("/tmp/test_project.pdf").write_bytes(pdf_content.encode())
print(" Project PDF created")
PYSCRIPT

# Upload project
PROJECT_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/upload/project \
  -F "file=@/tmp/test_project.pdf")

PROJECT_ID=$(echo $PROJECT_RESPONSE | jq -r '.document_id')
echo " Project ID: $PROJECT_ID"

# Step 3: Create evaluation job
echo ""
echo "⚙️  Step 3: Creating evaluation job..."
JOB_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d "{\"cv_document_id\": \"$CV_ID\", \"project_document_id\": \"$PROJECT_ID\"}")

JOB_ID=$(echo $JOB_RESPONSE | jq -r '.job_id')
echo " Job ID: $JOB_ID"
echo ""

# Step 4: Monitor status
echo "📊 Step 4: Monitoring job status (max 60s)..."
for i in {1..60}; do
    STATUS_RESPONSE=$(curl -s http://localhost:8000/api/v1/evaluate/$JOB_ID/status)
    STATUS=$(echo $STATUS_RESPONSE | jq -r '.status')
    PROGRESS=$(echo $STATUS_RESPONSE | jq -r '.progress_percentage')
    STAGE=$(echo $STATUS_RESPONSE | jq -r '.current_stage')
    
    if [ $((i % 5)) -eq 0 ] || [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
        echo "   [${i}s] Status: $STATUS | Stage: $STAGE | Progress: ${PROGRESS}%"
    fi
    
    if [ "$STATUS" = "completed" ]; then
        echo ""
        echo " JOB COMPLETED!"
        echo ""
        
        # Get results
        echo "📈 Step 5: Fetching results..."
        RESULT=$(curl -s http://localhost:8000/api/v1/evaluate/$JOB_ID/result)
        
        echo "=========================================="
        echo "📊 EVALUATION RESULTS"
        echo "=========================================="
        echo ""
        echo "CV Match Rate: $(echo $RESULT | jq -r '.cv_match_rate')%"
        echo "Project Score: $(echo $RESULT | jq -r '.project_score')%"
        echo "Recommendation: $(echo $RESULT | jq -r '.recommendation')"
        echo ""
        echo "Cost: $$(echo $RESULT | jq -r '.total_cost')"
        echo "Processing Time: $(echo $RESULT | jq -r '.processing_time_seconds')s"
        echo "Total Tokens: $(echo $RESULT | jq -r '.total_tokens_used')"
        echo ""
        echo "CV Feedback Preview:"
        echo "$(echo $RESULT | jq -r '.cv_feedback' | head -c 200)..."
        echo ""
        echo "=========================================="
        echo " TEST COMPLETE!"
        echo "=========================================="
        exit 0
    fi
    
    if [ "$STATUS" = "failed" ]; then
        echo ""
        echo "❌ JOB FAILED!"
        ERROR=$(echo $STATUS_RESPONSE | jq -r '.error_message')
        echo "Error: $ERROR"
        exit 1
    fi
    
    sleep 1
done

echo ""
echo "  Timeout: Job still pending after 60s"
echo "This means Celery worker might not be running or processing is very slow"
echo ""
echo "To check Celery worker:"
echo "  ps aux | grep celery"
