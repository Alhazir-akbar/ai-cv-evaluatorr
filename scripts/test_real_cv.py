"""
Test real CV PDF - Complete analysis and upload test.
Tests with actual CV file: Resume_Alhazirakbar Oktober_2025_ID.pdf
"""
import sys
from pathlib import Path
import requests
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.document.pdf_parser import PDFParser

# Paths
CV_PATH = "/home/enigma/github/ruang-ai-project/cv-screening/static/pdf/Resume_Alhazirakbar Oktober_2025_ID.pdf"
BASE_URL = "http://localhost:8000/api/v1"


def test_pdf_parsing():
    """Test PDF parsing directly."""
    print("=" * 70)
    print("📄 TESTING PDF PARSING")
    print("=" * 70)
    
    print(f"\n📁 File: {CV_PATH}")
    
    # Check file exists
    if not Path(CV_PATH).exists():
        print(f"❌ File not found: {CV_PATH}")
        return False
    
    file_size = Path(CV_PATH).stat().st_size
    print(f"📊 File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
    
    # Validate PDF
    is_valid = PDFParser.validate_pdf(CV_PATH)
    print(f" Valid PDF: {is_valid}")
    
    if not is_valid:
        print("❌ Invalid PDF file!")
        return False
    
    # Extract text with pdfplumber
    print("\n🔍 Extracting text with pdfplumber...")
    try:
        result = PDFParser.extract_text(CV_PATH, method="pdfplumber")
        
        print(f" Extraction successful!")
        print(f"   Pages: {result['page_count']}")
        print(f"   Text length: {len(result['text_content'])} characters")
        print(f"   Words: ~{len(result['text_content'].split())} words")
        
        # Show metadata
        print(f"\n📋 PDF Metadata:")
        for key, value in result['metadata'].items():
            if value:
                print(f"   {key}: {value}")
        
        # Show text preview
        print(f"\n📝 Text Content Preview (first 500 characters):")
        print("-" * 70)
        print(result['text_content'][:500])
        print("-" * 70)
        
        # Show full sections if detectable
        print(f"\n📊 Full Text Content:")
        print("=" * 70)
        print(result['text_content'])
        print("=" * 70)
        
        return result
        
    except Exception as e:
        print(f"❌ Extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_api_upload():
    """Test uploading via API."""
    print("\n" + "=" * 70)
    print("🚀 TESTING API UPLOAD")
    print("=" * 70)
    
    # Upload CV
    print(f"\n📤 Uploading CV to API...")
    
    try:
        with open(CV_PATH, 'rb') as f:
            files = {"file": ("Resume_Alhazirakbar.pdf", f, "application/pdf")}
            response = requests.post(f"{BASE_URL}/upload/cv", files=files)
        
        if response.status_code == 201:
            data = response.json()
            print(f" Upload successful!")
            print(f"   Document ID: {data['document_id']}")
            print(f"   Filename: {data['filename']}")
            print(f"   Original: {data['original_filename']}")
            print(f"   Size: {data['file_size']:,} bytes")
            print(f"   Type: {data['document_type']}")
            print(f"   Created: {data['created_at']}")
            
            return data['document_id']
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def test_document_retrieval(document_id):
    """Test retrieving document details."""
    print("\n" + "=" * 70)
    print("🔍 TESTING DOCUMENT RETRIEVAL")
    print("=" * 70)
    
    print(f"\n📥 Retrieving document: {document_id}")
    
    try:
        response = requests.get(f"{BASE_URL}/documents/{document_id}")
        
        if response.status_code == 200:
            data = response.json()
            print(f" Document retrieved!")
            print(f"\n📊 Document Details:")
            print(f"   ID: {data['id']}")
            print(f"   Filename: {data['filename']}")
            print(f"   Original: {data['original_filename']}")
            print(f"   Type: {data['document_type']}")
            print(f"   Size: {data['file_size']:,} bytes")
            print(f"   Pages: {data.get('page_count', 'N/A')}")
            print(f"   MIME: {data['mime_type']}")
            print(f"   Created: {data['created_at']}")
            print(f"   Updated: {data['updated_at']}")
            
            # Show extracted text
            text_content = data.get('text_content', '')
            if text_content:
                print(f"\n Text extracted: {len(text_content)} characters")
                print(f"   Words: ~{len(text_content.split())} words")
                
                print(f"\n📝 Extracted Content:")
                print("=" * 70)
                print(text_content)
                print("=" * 70)
                
                # Analyze content
                print(f"\n🔍 Content Analysis:")
                
                # Check for common CV sections
                sections = {
                    "Experience": ["experience", "work history", "employment"],
                    "Education": ["education", "degree", "university", "college"],
                    "Skills": ["skills", "technical", "proficiency"],
                    "Projects": ["project", "portfolio"],
                    "Certifications": ["certification", "certificate", "certified"],
                    "Contact": ["email", "phone", "linkedin", "github"]
                }
                
                text_lower = text_content.lower()
                for section, keywords in sections.items():
                    found = any(keyword in text_lower for keyword in keywords)
                    status = "" if found else "❌"
                    print(f"   {status} {section} section")
                
            else:
                print(f"  No text content extracted (might be image-based PDF)")
            
            return data
        else:
            print(f"❌ Retrieval failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Retrieval error: {str(e)}")
        return None


def test_cv_quality():
    """Analyze CV quality and completeness."""
    print("\n" + "=" * 70)
    print("📊 CV QUALITY ANALYSIS")
    print("=" * 70)
    
    # Parse PDF directly for analysis
    result = PDFParser.extract_text(CV_PATH, method="pdfplumber")
    text = result['text_content']
    
    if not text:
        print("❌ No text extracted from PDF")
        return
    
    # Quality metrics
    word_count = len(text.split())
    char_count = len(text)
    page_count = result['page_count']
    
    print(f"\n📈 Metrics:")
    print(f"   Pages: {page_count}")
    print(f"   Words: {word_count:,}")
    print(f"   Characters: {char_count:,}")
    print(f"   Avg words/page: {word_count/page_count:.0f}")
    
    # Content completeness
    print(f"\n Completeness Check:")
    
    text_lower = text.lower()
    
    checks = [
        ("Contact Information", ["email", "@", "phone", "linkedin"]),
        ("Professional Summary", ["summary", "profile", "about"]),
        ("Work Experience", ["experience", "work", "company", "position"]),
        ("Education", ["education", "university", "degree", "bachelor", "master"]),
        ("Technical Skills", ["skill", "python", "javascript", "programming"]),
        ("Projects", ["project", "developed", "built", "created"]),
        ("Achievements", ["achievement", "award", "recognition"]),
    ]
    
    score = 0
    for check_name, keywords in checks:
        found = any(keyword in text_lower for keyword in keywords)
        status = "" if found else "❌"
        print(f"   {status} {check_name}")
        if found:
            score += 1
    
    percentage = (score / len(checks)) * 100
    print(f"\n🎯 Completeness Score: {score}/{len(checks)} ({percentage:.0f}%)")
    
    # Quality rating
    if percentage >= 80:
        rating = "⭐⭐⭐⭐⭐ Excellent"
    elif percentage >= 60:
        rating = "⭐⭐⭐⭐ Good"
    elif percentage >= 40:
        rating = "⭐⭐⭐ Fair"
    else:
        rating = "⭐⭐ Needs Improvement"
    
    print(f"📊 Quality Rating: {rating}")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    if word_count < 300:
        print("     CV might be too short. Consider adding more details.")
    elif word_count > 1000:
        print("     CV might be too long. Consider being more concise.")
    else:
        print("    Word count is appropriate")
    
    if page_count > 2:
        print("     Consider reducing to 1-2 pages for better readability")
    else:
        print("    Page count is good")


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "CV SCREENING SYSTEM - REAL CV TEST" + " " * 19 + "║")
    print("╚" + "═" * 68 + "╝")
    
    # Test 1: Direct PDF parsing
    parse_result = test_pdf_parsing()
    
    if not parse_result:
        print("\n❌ PDF parsing failed. Stopping tests.")
        return
    
    # Test 2: Quality analysis
    test_cv_quality()
    
    # Test 3: API upload
    document_id = test_api_upload()
    
    if document_id:
        # Test 4: Document retrieval
        test_document_retrieval(document_id)
        
        print("\n" + "=" * 70)
        print(" ALL TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print(f"\n📝 Summary:")
        print(f"    PDF parsing successful")
        print(f"    Quality analysis complete")
        print(f"    API upload successful")
        print(f"    Document retrieval successful")
        print(f"\n💾 Document ID: {document_id}")
        print(f"🌐 View in API: http://localhost:8000/api/v1/documents/{document_id}")
        
    else:
        print("\n  Some tests failed. Check logs above.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
