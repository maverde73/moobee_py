"""
CV Extractor API Routes - FastAPI
Data: 30 Settembre 2025, 18:45

Endpoints per estrazione CV (MVP version)
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import os
import sys
import tempfile
import time
from pathlib import Path

# Add AI directory to path
sys.path.append(str(Path(__file__).parent.parent.parent / 'AI'))

from langchain.chat_models import ChatOpenAI
from AI.cv_skills_extractor.cv_extractors_mvp import extract_cv_mvp
from AI.Rag.vector_search_retrieve import load_document_simple

router = APIRouter(prefix="/api/cv", tags=["cv_extractor"])


@router.post("/extract-mvp")
async def extract_cv_mvp_endpoint(
    file: UploadFile = File(...)
):
    """
    Extract CV information using simplified MVP extractors

    Args:
        file: CV file (PDF or DOCX)

    Returns:
        JSON with extracted CV data:
        - personal_info
        - education
        - work_experience
    """
    start_time = time.time()
    temp_file_path = None

    try:
        print(f"\n=== CV Extraction MVP Started ===")
        print(f"Filename: {file.filename}")
        print(f"Content-Type: {file.content_type}")

        # Validate file type
        if not file.content_type in ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and DOCX files are supported"
            )

        # Save uploaded file temporarily
        suffix = '.pdf' if 'pdf' in file.content_type else '.docx'
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        print(f"Saved to temp file: {temp_file_path}")

        # 1. Extract text from file
        print("Extracting text from document...")

        try:
            cv_text = load_document_simple(temp_file_path)

            if not cv_text or len(cv_text.strip()) < 100:
                raise HTTPException(
                    status_code=400,
                    detail="Could not extract sufficient text from CV. File may be corrupted or empty."
                )

            print(f"Extracted {len(cv_text)} characters of text")

        except Exception as e:
            print(f"Error extracting text: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error extracting text from CV: {str(e)}"
            )

        # 2. Initialize LLM
        print("Initializing LLM...")

        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise HTTPException(
                status_code=500,
                detail="OPENAI_API_KEY not configured"
            )

        llm = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=api_key,
            request_timeout=120
        )

        # 3. Extract CV data using MVP extractors
        print("Running MVP extraction...")

        extraction_result = await extract_cv_mvp(cv_text, llm)

        # 4. Add metadata
        processing_time = time.time() - start_time

        result = {
            "success": True,
            "filename": file.filename,
            "personal_info": extraction_result.get("personal_info", {}),
            "education": extraction_result.get("education", []),
            "work_experience": extraction_result.get("work_experience", []),
            "extraction_date": extraction_result.get("extraction_date"),
            "processing_time": processing_time,
            "model_used": "gpt-4",
            "mvp_version": extraction_result.get("mvp_version", "1.0")
        }

        print(f"=== Extraction completed in {processing_time:.2f}s ===")
        print(f"Found {len(result['education'])} education entries")
        print(f"Found {len(result['work_experience'])} work experiences")

        return JSONResponse(content=result)

    except HTTPException:
        raise

    except Exception as e:
        print(f"Error during CV extraction: {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"CV extraction failed: {str(e)}"
        )

    finally:
        # Clean up temp file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                print(f"Cleaned up temp file: {temp_file_path}")
            except Exception as e:
                print(f"Error cleaning up temp file: {e}")


@router.get("/health")
async def cv_extractor_health():
    """
    Health check for CV extractor service
    """
    return {
        "success": True,
        "service": "CV Extractor MVP",
        "status": "healthy",
        "version": "1.0"
    }


@router.post("/extract-test")
async def extract_cv_test(text: str):
    """
    Test endpoint - extract from raw text (no file upload)

    Args:
        text: Raw CV text

    Returns:
        Extraction result
    """
    try:
        print("Running test extraction on raw text...")

        # Initialize LLM
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise HTTPException(
                status_code=500,
                detail="OPENAI_API_KEY not configured"
            )

        llm = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=api_key
        )

        # Extract
        result = await extract_cv_mvp(text, llm)

        return JSONResponse(content={
            "success": True,
            "data": result
        })

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Test extraction failed: {str(e)}"
        )
