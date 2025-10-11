"""
CV Extractor Router - FastAPI
Data: 30 Settembre 2025, 21:45

Router per estrazione completa CV (Personal Info, Education, Work Experience)
"""

import os
import tempfile
import logging
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from langchain_openai import ChatOpenAI

# Import extractor functions
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
from AI.cv_skills_extractor.cv_extractors_mvp import extract_cv_mvp
from AI.cv_skills_extractor.cv_pipelines import CVSkillsPipeline
from AI.cv_skills_extractor.pydantic_models import SeniorityAssessment
from AI.cv_skills_extractor.prompts import prompt_extract_seniority_and_others
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.llm_factory import make_chat

# Import for PDF/DOCX text extraction
try:
    from pypdf import PdfReader
except ImportError:
    from PyPDF2 import PdfReader
from docx import Document as DocxDocument

logger = logging.getLogger(__name__)

router = APIRouter()


def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from PDF or DOCX file

    Args:
        file_path: Path to the file

    Returns:
        Extracted text as string
    """
    if file_path.lower().endswith('.pdf'):
        # Extract from PDF
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()

    elif file_path.lower().endswith('.docx'):
        # Extract from DOCX
        doc = DocxDocument(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text.strip()

    else:
        raise ValueError(f"Unsupported file type: {file_path}")


@router.post("/extract-mvp")
async def extract_cv_mvp_endpoint(
    request: Request,
    file: UploadFile = File(...)
):
    """
    Extract CV information using simplified MVP extractors
    
    Extracts:
    - Personal Info (name, email, phone, location)
    - Education (degree, institution, dates)
    - Work Experience (company, title, dates, description)
    
    Returns JSON with extracted data
    """
    request_id = request.headers.get('X-Request-ID', 'no-id')
    logger.info(f"[{request_id}] CV extraction request for file: {file.filename}")
    
    temp_file_path = None
    
    try:
        # Validate file type
        allowed_types = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")
        
        # Determine file extension
        filename = file.filename.lower()
        if filename.endswith('.pdf'):
            suffix = '.pdf'
        elif filename.endswith('.docx'):
            suffix = '.docx'
        else:
            raise HTTPException(status_code=400, detail="File must have .pdf or .docx extension")
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        logger.info(f"[{request_id}] File saved to temp: {temp_file_path}")

        # Extract text from file
        logger.info(f"[{request_id}] Extracting text from {suffix}...")
        cv_text = extract_text_from_file(temp_file_path)
        
        if not cv_text or len(cv_text) < 100:
            raise HTTPException(status_code=400, detail="Could not extract text from file or text too short")
        
        logger.info(f"[{request_id}] Extracted {len(cv_text)} characters")

        # Save extracted text to file for testing/debugging
        try:
            text_output_dir = "/home/mgiurelli/sviluppo/moobee/cv_extracted/text"
            os.makedirs(text_output_dir, exist_ok=True)

            # Create filename based on original filename
            base_filename = os.path.splitext(file.filename)[0]
            text_filename = f"{base_filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            text_filepath = os.path.join(text_output_dir, text_filename)

            with open(text_filepath, 'w', encoding='utf-8') as f:
                f.write(cv_text)

            logger.info(f"[{request_id}] Extracted text saved to: {text_filepath}")
        except Exception as e:
            logger.warning(f"[{request_id}] Could not save extracted text: {e}")

        # Get OpenAI API key
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="OPENAI_API_KEY not configured")
        
        # Initialize LLM
        llm = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=api_key
        )
        
        # Extract CV data using MVP extractors
        logger.info(f"[{request_id}] Starting MVP extraction...")
        mvp_result = await extract_cv_mvp(cv_text, llm)

        logger.info(f"[{request_id}] MVP extraction completed in {mvp_result.get('processing_time', 0):.2f}s")

        # Now extract skills and role using CVSkillsPipeline (like /cv/analyze)
        logger.info(f"[{request_id}] Starting Skills & Role extraction...")

        try:
            # Initialize CVSkillsPipeline (same as cv_analysis.py)
            skills_pipeline = CVSkillsPipeline(
                llm_extract=make_chat("gpt-4o-mini", temperature=0.4),
                llm_desc=make_chat("gpt-4o-mini", temperature=0.4),
                llm_vector=make_chat("gpt-4o-mini", temperature=0.0),
                collection_name="extended_descriptions_skills",
                id_key="id",
                entity_key="Skill",
                metadata_keys=["NameKnown_Skill"],
                extractor_concurrency=6,
                desc_batch_size=150,
                vector_k=5,
                skill_types_filter=None  # Process ALL skill types including soft skills, digital skills, languages
            )

            # Extract skills using new CVSkillsPipeline
            logger.info(f"[{request_id}] Extracting skills...")
            skills_result = await skills_pipeline.run(cv_text)

            # DEBUG: Log the full result structure
            logger.info(f"[{request_id}] Skills result keys: {skills_result.keys() if skills_result else 'None'}")
            if skills_result:
                logger.info(f"[{request_id}] extracted_skills count: {len(skills_result.get('extracted_skills', []))}")
                logger.info(f"[{request_id}] other count: {len(skills_result.get('other', []))}")
                logger.info(f"[{request_id}] not_found count: {len(skills_result.get('not_found', []))}")
                logger.info(f"[{request_id}] enriched count: {len(skills_result.get('enriched', []))}")

            # Format skills list: extract only "extracted_skills" (matched + matched_rag)
            skills_list = []
            if skills_result:
                # Get successfully matched skills
                extracted = skills_result.get("extracted_skills", [])

                # Convert to simple list format for JSON output
                for skill in extracted:
                    skills_list.append({
                        "skill_name": skill.get("skill_name"),
                        "skill_type": str(skill.get("skill_type", "")).replace("SkillType.", ""),
                        "matched_skill": skill.get("matched_skill"),
                        "skill_id": skill.get("id"),
                        "confidence": 0.9 if skill.get("matched_skill") else 0.7,
                        "matched_in_db": bool(skill.get("id"))
                    })

            logger.info(f"[{request_id}] Extracted {len(skills_list)} skills")

            # Extract seniority/role
            logger.info(f"[{request_id}] Extracting seniority...")
            seniority_chain = AsyncSimpleChain(
                llm=make_chat("gpt-4o-mini", temperature=0.3),
                prompt_str=prompt_extract_seniority_and_others,
                pydantic_class=SeniorityAssessment,
                outputstructured=True
            )

            seniority_result = await seniority_chain({
                "cv_text": cv_text,
                "text": cv_text,
                "J1,J2": "J1,J2",
                "M1,M2": "M1,M2",
                "S1,S2": "S1,S2",
                '"J1","J2","M1","M2","S1","S2"': '"J1","J2","M1","M2","S1","S2"'
            })

            # Build seniority_info
            seniority_info = {}
            if seniority_result and not seniority_result.get("error"):
                seniority_info = {
                    "role": seniority_result.get("role", "Unknown"),
                    "track": str(seniority_result.get("track", "Unknown")),
                    "subtrack": seniority_result.get("subtrack"),
                    "seniority": str(seniority_result.get("seniority", "unknown")).lower(),
                    "grade": str(seniority_result.get("grade")) if seniority_result.get("grade") else None,
                    "years_experience": int(seniority_result.get("relevant_years", 0)),
                    "reasoning": seniority_result.get("reasoning", "")
                }

            logger.info(f"[{request_id}] Skills & Role extraction completed")

            # Merge results
            extraction_result = {
                **mvp_result,
                "seniority_info": seniority_info,
                "skills": skills_list
            }
        except Exception as e:
            logger.warning(f"[{request_id}] Skills & Role extraction failed: {e}. Continuing with MVP only.")
            extraction_result = mvp_result

        logger.info(f"[{request_id}] Complete extraction finished")

        # Save complete JSON result to file for testing/debugging
        try:
            json_output_dir = "/home/mgiurelli/sviluppo/moobee/cv_extracted/json"
            os.makedirs(json_output_dir, exist_ok=True)

            # Create filename based on original filename
            base_filename = os.path.splitext(file.filename)[0]
            json_filename = f"{base_filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            json_filepath = os.path.join(json_output_dir, json_filename)

            # Prepare complete JSON with all metadata including skills and seniority
            complete_result = {
                "success": True,
                "filename": file.filename,
                "file_size_bytes": os.path.getsize(temp_file_path),
                "extraction_date": extraction_result.get("extraction_date"),
                "processing_time": extraction_result.get("processing_time"),
                "model_used": extraction_result.get("model_used", "gpt-4"),
                "mvp_version": extraction_result.get("mvp_version", "1.0"),
                "personal_info": extraction_result.get("personal_info", {}),
                "education": extraction_result.get("education", []),
                "work_experience": extraction_result.get("work_experience", []),
                "seniority_info": extraction_result.get("seniority_info", {}),
                "skills": extraction_result.get("skills", [])
            }

            with open(json_filepath, 'w', encoding='utf-8') as f:
                json.dump(complete_result, f, ensure_ascii=False, indent=2)

            logger.info(f"[{request_id}] Complete JSON saved to: {json_filepath}")
        except Exception as e:
            logger.warning(f"[{request_id}] Could not save JSON result: {e}")

        # Build response - Include ALL extracted fields
        result = {
            "success": True,
            "filename": file.filename,
            "personal_info": extraction_result.get("personal_info", {}),
            "education": extraction_result.get("education", []),
            "work_experience": extraction_result.get("work_experience", []),
            "languages": extraction_result.get("languages", []),
            "certifications": extraction_result.get("certifications", []),
            "domain_knowledge": extraction_result.get("domain_knowledge", {}),
            "seniority_info": extraction_result.get("seniority_info", {}),
            "skills": extraction_result.get("skills", []),
            "extraction_date": extraction_result.get("extraction_date"),
            "processing_time": extraction_result.get("processing_time"),
            "model_used": extraction_result.get("model_used", "gpt-4"),
            "mvp_version": extraction_result.get("mvp_version", "1.2")
        }
        
        return JSONResponse(content=result)
    
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"[{request_id}] Error during CV extraction: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"CV extraction failed: {str(e)}")
    
    finally:
        # Cleanup temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                logger.info(f"[{request_id}] Temp file deleted: {temp_file_path}")
            except Exception as e:
                logger.warning(f"[{request_id}] Could not delete temp file: {e}")


@router.get("/extractor-health")
async def extractor_health():
    """
    Health check for CV extractor
    """
    api_key = os.getenv('OPENAI_API_KEY')

    return {
        "success": True,
        "service": "CV Extractor MVP",
        "status": "healthy",
        "openai_configured": bool(api_key),
        "version": "1.2"  # Updated: Added language CEF + domain knowledge extraction
    }
