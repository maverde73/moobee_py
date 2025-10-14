"""
CV Analyzer Router - FastAPI
Analisi CV completa con estrazione skills, ruoli e seniority

Author: AI Assistant
Date: 5 October 2025, 18:15
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Form, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any, List
import os
import sys
from pathlib import Path
import asyncio
from datetime import datetime
import json
import logging
import tempfile
import asyncpg

# Imports from "nuove funzioni" directory (path configured in start_api_server.py)
from AI.cv_skills_extractor.cv_pipelines import AnalysisCV
from AI.cv_skills_extractor.cv_extractors_mvp import (
    extract_personal_info_simple,
    extract_education_simple,
    extract_work_experience_simple,
    extract_languages_simple,
    extract_certifications_simple,
    extract_domain_knowledge
)
from chains.config_chain import llm_class, llm_desc, llm_vector
from pydantic import BaseModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

# Import calculate_cost with explicit path handling
import sys
from pathlib import Path
BE_PY_DIR = Path(__file__).resolve().parents[2]  # Go up from api/routers/ to BE_py/
if str(BE_PY_DIR) not in sys.path:
    sys.path.insert(0, str(BE_PY_DIR))
from utils.llm_audit import calculate_cost

# Logger setup
logger = logging.getLogger(__name__)

# Router initialization
router = APIRouter(
    prefix="/cv-analyzer",
    tags=["CV Analysis"],
    responses={404: {"description": "Not found"}},
)


# Pydantic models for request/response
class AnalysisRequest(BaseModel):
    """Request model for CV analysis"""
    cv_text: str
    parallel: bool = True
    which: str = "both"  # "skills", "role", "both"


class AnalysisResponse(BaseModel):
    """Response model for CV analysis - Complete extraction"""
    success: bool
    filename: Optional[str] = None
    file_size_bytes: Optional[int] = None
    processing_time: float
    extraction_date: str

    # MVP Data (Personal Info, Education, Work Experience, Languages, Certifications, Domain Knowledge)
    personal_info: Optional[Dict[str, Any]] = None
    education: Optional[List[Dict[str, Any]]] = None
    work_experience: Optional[List[Dict[str, Any]]] = None
    languages: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    domain_knowledge: Optional[Dict[str, List[str]]] = None

    # AI Analysis Data (Skills and Role)
    skills: Optional[Dict[str, Any]] = None
    role: Optional[Dict[str, Any]] = None

    # Raw Extracted Text and Token Metrics (for database storage)
    extracted_text: Optional[str] = None
    llm_tokens_used: Optional[int] = None
    extraction_cost: Optional[float] = None  # Cost in USD
    llm_model_used: Optional[str] = None

    error: Optional[str] = None


# Initialize AnalysisCV instance (singleton)
analysis_cv = None

# Database connection pool (singleton)
db_pool = None


async def get_db_pool():
    """Get or create asyncpg connection pool"""
    global db_pool
    if db_pool is None:
        database_url = os.getenv('PG_URL')
        if not database_url:
            raise RuntimeError("PG_URL environment variable not set")
        db_pool = await asyncpg.create_pool(
            database_url,
            min_size=2,
            max_size=10,
            command_timeout=60
        )
        logger.info("Database connection pool created")
    return db_pool


def get_analysis_instance():
    """Get or create AnalysisCV singleton instance"""
    global analysis_cv
    if analysis_cv is None:
        # Qdrant configuration
        qdrant_url = "https://qdrant-production-31f8.up.railway.app"

        # Initialize OpenAI embeddings for vector search
        embeddings_model = OpenAIEmbeddings(
            model="text-embedding-ada-002",
            openai_api_key=os.getenv('OPENAI_API_KEY')
        )

        analysis_cv = AnalysisCV(
            llm_role=llm_class,
            llm_extract=llm_class,
            llm_desc=llm_desc,
            llm_vector=llm_vector,
            embeddings=embeddings_model,  # ✅ ADD MISSING PARAMETER
            vs_endpoint_name=qdrant_url,
            vs_index_fullname="extended_descriptions_skills"
        )
    return analysis_cv


def _is_text_well_structured(text: str) -> bool:
    """
    Heuristic check to determine if CV text is well-structured.

    A well-structured CV should have:
    - Personal info (name, contact) BEFORE work experience
    - Skills section identifiable
    - Logical section order

    Args:
        text: Extracted CV text

    Returns:
        True if text appears well-structured, False if likely mixed/messy
    """
    if not text or len(text) < 100:
        return False

    text_lower = text.lower()

    # Keywords that should appear in PERSONAL INFO section (early in CV)
    personal_keywords = [
        'telefono', 'phone', 'email', '@',
        'nato', 'birth', 'data di nascita',
        'nazionalità', 'nationality',
        'indirizzo', 'address', 'via', 'città'
    ]

    # Keywords that should appear in WORK EXPERIENCE section (later in CV)
    experience_keywords = [
        'esperienza lavorativa', 'work experience',
        'esperienza professionale', 'professional experience',
        'lavoro', 'employment', 'azienda', 'company'
    ]

    # Skills keywords (should appear before or around experience)
    skills_keywords = [
        'competenze', 'skills', 'tecnologie', 'technologies',
        'linguaggi', 'programming', 'framework'
    ]

    # Find first occurrence position of each category
    def find_first_position(keywords):
        positions = [text_lower.find(kw) for kw in keywords if kw in text_lower]
        return min(positions) if positions else 9999

    personal_pos = find_first_position(personal_keywords)
    experience_pos = find_first_position(experience_keywords)
    skills_pos = find_first_position(skills_keywords)

    # VALIDATION RULES
    # 1. Personal info should appear before experience
    if experience_pos < personal_pos and personal_pos < 9999:
        logger.debug(f"[Validation] ❌ Experience ({experience_pos}) appears before personal info ({personal_pos})")
        return False

    # 2. Check for mixed/interleaved content (skills mixed with names)
    # Look for patterns like "React Java Claudio Huang" in first 20 lines
    name_pattern_matches = len([
        line for line in text.split('\n')[:20]
        if any(title in line.lower() for title in ['developer', 'engineer', 'designer', 'manager'])
           and any(skill in line.lower() for skill in ['react', 'java', 'python', 'javascript'])
    ])

    if name_pattern_matches > 3:
        logger.debug(f"[Validation] ❌ Found {name_pattern_matches} lines with mixed name/title/skills")
        return False

    # 3. Text should have reasonable length
    if len(text) < 500:
        logger.debug("[Validation] ⚠️ Text too short, may be incomplete")
        return False

    logger.debug(f"[Validation] ✅ Text structure looks good (personal: {personal_pos}, exp: {experience_pos}, skills: {skills_pos})")
    return True


async def _restructure_cv_text_with_ai(mixed_text: str) -> str:
    """
    Use GPT-4o to restructure mixed/messy CV text into proper sections.

    This is a fallback when LlamaParse produces mixed-column output.

    Args:
        mixed_text: CV text with potentially mixed columns

    Returns:
        Restructured text with clear sections
    """
    from langchain_core.messages import HumanMessage

    prompt = f"""Il seguente testo è stato estratto da un CV in formato PDF, ma le colonne sono mescolate.

Il CV originale probabilmente aveva:
- COLONNA SINISTRA: Informazioni personali, competenze, lingue
- COLONNA DESTRA: Esperienza lavorativa, formazione, certificazioni

TESTO MESCOLATO:
{mixed_text}

COMPITO:
Riorganizza il testo in un formato logico e leggibile, seguendo questa struttura:

## Informazioni Personali
- Nome e cognome
- Contatti (telefono, email)
- Indirizzo
- Data di nascita
- Nazionalità

## Competenze Tecniche
- Linguaggi di programmazione
- Framework e librerie
- Strumenti e tecnologie

## Lingue
- Lingue conosciute con livelli

## Esperienza Lavorativa
Per ogni esperienza:
- Titolo posizione
- Nome azienda
- Date (inizio - fine o Presente)
- Descrizione e responsabilità
- Progetti e task

## Formazione Scolastica & Corsi
- Titoli di studio
- Università/Scuole
- Date
- Corsi professionali

## Certificazioni
(se presenti)

REGOLE IMPORTANTI:
1. NON inventare informazioni - usa SOLO ciò che è presente nel testo
2. Se una sezione non ha informazioni, omettila
3. Mantieni le date esatte come nel testo originale
4. Mantieni i nomi di aziende, università, certificazioni ESATTAMENTE come scritti
5. Usa il formato Markdown con ## per i titoli di sezione
6. Usa elenchi puntati dove appropriato

Restituisci SOLO il testo ristrutturato, senza commenti introduttivi o conclusivi."""

    try:
        logger.info("[AI Restructuring] 🤖 Calling GPT-4o to restructure text...")

        llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
        response = await llm.ainvoke([HumanMessage(content=prompt)])

        restructured = response.content

        logger.info(f"[AI Restructuring] ✅ Restructured {len(mixed_text)} → {len(restructured)} chars")

        return restructured

    except Exception as e:
        logger.error(f"[AI Restructuring] ❌ Error: {e}")
        logger.warning("[AI Restructuring] ⚠️ Falling back to original text")
        return mixed_text  # Fallback to original if restructuring fails


async def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from PDF or DOCX file with column-aware parsing

    For PDFs: Uses LlamaParse with column detection
    For DOCX: Uses python-docx
    For TXT: Direct read

    Includes validation and AI restructuring fallback for mixed-column layouts.

    Args:
        file_path: Path to PDF, DOCX, or TXT file

    Returns:
        Extracted text as string, properly structured

    Raises:
        ValueError: If file type is not supported or extraction fails
    """
    file_lower = file_path.lower()

    if file_lower.endswith('.pdf'):
        # Extract text from PDF using LlamaParse (column-aware)
        try:
            from llama_cloud_services import LlamaParse

            llama_api_key = os.getenv("LLAMA_CLOUD_API_KEY")
            if not llama_api_key:
                logger.warning("LLAMA_CLOUD_API_KEY not found, falling back to PyPDF2")
                return _extract_pdf_fallback(file_path)

            logger.info(f"[PDF Parser] Parsing PDF with LlamaParse (advanced mode): {file_path}")

            parser = LlamaParse(
                api_key=llama_api_key,
                parse_mode="parse_page_with_agent",
                model="openai-gpt-4-1-mini",
                high_res_ocr=True,
                adaptive_long_table=True,
                outlined_table_extraction=True,
                output_tables_as_HTML=True,
                page_separator="\n\n---\n\n",
                # Column-aware parsing instruction
                parsing_instruction="""
                This is a Curriculum Vitae (CV/Resume) document that may have a 2-column layout.

                LAYOUT STRUCTURE:
                - Left column (sidebar): Personal information, contact details, skills, languages
                - Right column (main): Professional summary, work experience, education, certifications

                PARSING RULES:
                1. Parse each column separately - DO NOT mix left and right column content
                2. Maintain the logical reading order within each column
                3. Start with left column content, then right column content
                4. Preserve section headers (Personal Info, Skills, Experience, Education)
                5. Keep bullet points and lists properly formatted
                6. Extract tables (if any) as structured HTML

                OUTPUT FORMAT:
                Structure the output clearly with proper section separation.
                Use the page separator to delimit pages.
                """
            )

            result = await parser.aparse(file_path)

            # Get markdown documents with page splitting
            markdown_documents = result.get_markdown_documents(split_by_page=True)
            extracted_text = "\n\n".join([doc.text for doc in markdown_documents])

            logger.info(f"[PDF Parser] Text extracted: {len(extracted_text)} characters")

            # Validate text structure
            if _is_text_well_structured(extracted_text):
                logger.info("[PDF Parser] ✅ Text structure validated - looks good!")
                return extracted_text

            # Restructure if needed
            logger.warning("[PDF Parser] ⚠️ Text appears mixed - applying AI restructuring...")
            restructured_text = await _restructure_cv_text_with_ai(extracted_text)
            logger.info("[PDF Parser] ✅ Text restructured successfully")

            return restructured_text

        except Exception as e:
            logger.error(f"[PDF Parser] LlamaParse failed: {e}, falling back to PyPDF2")
            return _extract_pdf_fallback(file_path)

    elif file_lower.endswith('.docx'):
        # Extract text from DOCX
        try:
            from docx import Document as DocxDocument
        except ImportError:
            raise ValueError("python-docx library not installed. Cannot process DOCX files.")

        try:
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text.strip()
        except Exception as e:
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")

    elif file_lower.endswith('.txt'):
        # Plain text file
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            raise ValueError(f"Failed to read text file: {str(e)}")

    else:
        raise ValueError(f"Unsupported file type: {file_path}. Only PDF, DOCX, and TXT are supported.")


def _extract_pdf_fallback(file_path: str) -> str:
    """Fallback PDF extraction using PyPDF2 when LlamaParse is not available"""
    try:
        from pypdf import PdfReader
    except ImportError:
        from PyPDF2 import PdfReader

    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text.strip()
    except Exception as e:
        raise ValueError(f"Failed to extract text from PDF: {str(e)}")


async def process_cv_in_background(
    file_path: str,
    extraction_id: str,
    parallel: bool = True,
    which: str = "both"
):
    """
    Background task: Process CV and write results directly to database.

    This function runs after HTTP response is sent, avoiding timeout issues.

    Args:
        file_path: Path to uploaded CV file
        extraction_id: UUID of cv_extractions record
        parallel: Run skills and role extraction in parallel
        which: What to extract - "skills", "role", or "both"
    """
    start_time = datetime.now()

    try:
        logger.info(f"[BG {extraction_id}] 🚀 Starting background processing")

        # Update status to 'processing'
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            await conn.execute("""
                UPDATE cv_extractions
                SET status = 'processing', updated_at = NOW()
                WHERE id = $1
            """, extraction_id)

        logger.info(f"[BG {extraction_id}] Status: PROCESSING")

        # Extract text from file
        logger.info(f"[BG {extraction_id}] Extracting text from file...")
        cv_text = await extract_text_from_file(file_path)
        logger.info(f"[BG {extraction_id}] Extracted {len(cv_text)} characters")

        # Initialize LLM for MVP extractors
        llm_mvp = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=os.getenv('OPENAI_API_KEY')
        )

        # STEP 1: Extract MVP data with token tracking
        mvp_total_tokens = 0
        mvp_model = "gpt-4"

        # Personal Info
        try:
            logger.info(f"[BG {extraction_id}] Extracting personal info...")
            result = await extract_personal_info_simple(cv_text, llm_mvp)
            personal_info = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            mvp_model = result["usage"]["model"]
            logger.info(f"[BG {extraction_id}] Personal info: {personal_info.get('full_name', 'N/A')} [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Personal info failed: {e}")
            personal_info = None

        # Education
        try:
            logger.info(f"[BG {extraction_id}] Extracting education...")
            result = await extract_education_simple(cv_text, llm_mvp)
            education = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"[BG {extraction_id}] Education: {len(education)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Education failed: {e}")
            education = []

        # Work Experience
        try:
            logger.info(f"[BG {extraction_id}] Extracting work experience...")
            result = await extract_work_experience_simple(cv_text, llm_mvp)
            work_experience = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"[BG {extraction_id}] Work experience: {len(work_experience)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Work experience failed: {e}")
            work_experience = []

        # Languages
        try:
            logger.info(f"[BG {extraction_id}] Extracting languages...")
            result = await extract_languages_simple(cv_text, llm_mvp)
            languages = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"[BG {extraction_id}] Languages: {len(languages)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Languages failed: {e}")
            languages = []

        # Certifications
        try:
            logger.info(f"[BG {extraction_id}] Extracting certifications...")
            result = await extract_certifications_simple(cv_text, llm_mvp)
            certifications = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"[BG {extraction_id}] Certifications: {len(certifications)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Certifications failed: {e}")
            certifications = []

        # Domain Knowledge
        try:
            logger.info(f"[BG {extraction_id}] Extracting domain knowledge...")
            result = await extract_domain_knowledge(cv_text, llm_mvp)
            domain_knowledge = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"[BG {extraction_id}] Domain knowledge: {sum(len(v) for v in domain_knowledge.values())} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] Domain knowledge failed: {e}")
            domain_knowledge = {}

        logger.info(f"[BG {extraction_id}] ✅ MVP extraction: {mvp_total_tokens} tokens")

        # STEP 2: Run AI analysis (skills + role)
        skills_data = None
        role_data = None
        skills_role_tokens = 0
        skills_role_cost = 0.0

        try:
            logger.info(f"[BG {extraction_id}] Running AI analysis...")
            analysis = get_analysis_instance()
            result = await analysis.run(
                cv_text=cv_text,
                parallel=parallel,
                which=which
            )

            skills_data = result.get("skills")
            role_data = result.get("role")
            skills_role_tokens = result.get("tokens_used", 0)
            skills_role_cost = result.get("extraction_cost", 0.0)

            logger.info(f"[BG {extraction_id}] ✅ AI analysis: {skills_role_tokens} tokens")
        except Exception as e:
            logger.error(f"[BG {extraction_id}] AI analysis failed: {e}")

        # STEP 3: Calculate totals
        total_tokens = mvp_total_tokens + skills_role_tokens

        mvp_prompt_tokens = int(mvp_total_tokens * 0.9) if mvp_total_tokens > 0 else 0
        mvp_completion_tokens = int(mvp_total_tokens * 0.1) if mvp_total_tokens > 0 else 0
        mvp_cost = calculate_cost(mvp_model, mvp_prompt_tokens, mvp_completion_tokens)

        total_cost = mvp_cost + skills_role_cost

        processing_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"[BG {extraction_id}] Token summary: MVP={mvp_total_tokens}, Skills/Role={skills_role_tokens}, Total={total_tokens}")
        logger.info(f"[BG {extraction_id}] Cost summary: MVP=${mvp_cost:.6f}, Skills/Role=${skills_role_cost:.6f}, Total=${total_cost:.6f}")

        # STEP 4: Write to database (status='extracted')
        logger.info(f"[BG {extraction_id}] 💾 Writing results to database...")

        # Helper function to convert Enums to strings for JSON serialization
        def enum_to_str(obj):
            """Recursively convert Enum objects to strings"""
            from enum import Enum

            if isinstance(obj, Enum):
                return obj.value
            elif isinstance(obj, dict):
                return {k: enum_to_str(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [enum_to_str(item) for item in obj]
            else:
                return obj

        extraction_result_raw = {
            "personal_info": personal_info or {},
            "education": education or [],
            "work_experience": work_experience or [],
            "skills": skills_data or {},
            "languages": languages or {},
            "certifications": certifications or [],
            "domain_knowledge": domain_knowledge or {},
            "role": role_data or {}
        }

        # Convert all Enums to strings for JSON serialization
        extraction_result = enum_to_str(extraction_result_raw)

        async with pool.acquire() as conn:
            await conn.execute("""
                UPDATE cv_extractions
                SET
                    status = 'extracted',
                    extracted_text = $1,
                    extraction_result = $2,
                    llm_tokens_used = $3,
                    llm_cost = $4,
                    llm_model_used = $5,
                    processing_time_seconds = $6,
                    updated_at = NOW()
                WHERE id = $7
            """,
                cv_text,
                json.dumps(extraction_result),  # Now safe - all Enums converted
                total_tokens,
                total_cost,
                mvp_model,
                processing_time,
                extraction_id
            )

        logger.info(f"[BG {extraction_id}] 🎉 Status: EXTRACTED (processing took {processing_time:.2f}s)")

    except Exception as e:
        logger.error(f"[BG {extraction_id}] ❌ ERROR: {e}", exc_info=True)

        # Determine error phase
        error_phase = 'unknown'
        if 'extract_text_from_file' in str(e):
            error_phase = 'text_extraction'
        elif 'extract_personal_info' in str(e) or 'extract_education' in str(e):
            error_phase = 'mvp_extraction'
        elif 'AnalysisCV' in str(e) or 'analysis.run' in str(e):
            error_phase = 'ai_analysis'

        # Update database with failure
        try:
            pool = await get_db_pool()
            async with pool.acquire() as conn:
                await conn.execute("""
                    UPDATE cv_extractions
                    SET
                        status = 'failed',
                        error_message = $1,
                        error_phase = $2,
                        updated_at = NOW()
                    WHERE id = $3
                """, str(e), error_phase, extraction_id)
            logger.info(f"[BG {extraction_id}] Status: FAILED (phase: {error_phase})")
        except Exception as db_error:
            logger.error(f"[BG {extraction_id}] Failed to update database with error: {db_error}")

    finally:
        # Cleanup temp file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"[BG {extraction_id}] Temp file cleaned up")
            except Exception as cleanup_error:
                logger.warning(f"[BG {extraction_id}] Failed to cleanup temp file: {cleanup_error}")


@router.post("/analyze-text", response_model=AnalysisResponse)
async def analyze_cv_text(request: AnalysisRequest):
    """
    Analyze CV from raw text input

    Args:
        request: AnalysisRequest with cv_text and options

    Returns:
        AnalysisResponse with skills and role data

    Example:
        ```bash
        curl -X POST "http://localhost:8001/api/v1/cv-analyzer/analyze-text" \
          -H "Content-Type: application/json" \
          -d '{"cv_text": "Software Developer with 5 years experience in Python..."}'
        ```
    """
    try:
        start_time = datetime.now()

        # Get analysis instance
        analysis = get_analysis_instance()

        # Run analysis
        result = await analysis.run(
            cv_text=request.cv_text,
            parallel=request.parallel,
            which=request.which
        )

        # Calculate processing time
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()

        return AnalysisResponse(
            success=True,
            processing_time=processing_time,
            extraction_date=end_time.isoformat(),
            skills=result.get("skills"),
            role=result.get("role")
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"CV analysis failed: {str(e)}"
        )


@router.post("/analyze-file", response_model=AnalysisResponse)
async def analyze_cv_file(
    file: UploadFile = File(...),
    parallel: bool = Form(True),
    which: str = Form("both"),
    tenant_id: Optional[int] = Form(None),
    employee_id: Optional[int] = Form(None)
):
    """
    Analyze CV from uploaded file (PDF, DOCX, TXT)

    Args:
        file: Uploaded CV file
        parallel: Run skills and role extraction in parallel
        which: What to extract - "skills", "role", or "both"
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns:
        AnalysisResponse with extracted data

    Example:
        ```bash
        curl -X POST "http://localhost:8001/api/v1/cv-analyzer/analyze-file" \
          -F "file=@cv.pdf" \
          -F "parallel=true" \
          -F "which=both" \
          -F "tenant_id=1" \
          -F "employee_id=123"
        ```
    """
    temp_file_path = None

    try:
        start_time = datetime.now()

        # Validate file type
        allowed_extensions = ['.pdf', '.docx', '.doc', '.txt']
        file_ext = Path(file.filename).suffix.lower()

        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file_ext} not supported. Allowed: {allowed_extensions}"
            )

        # Save uploaded file temporarily
        temp_dir = Path("/tmp/cv_uploads")
        temp_dir.mkdir(exist_ok=True)

        temp_file_path = temp_dir / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"

        with open(temp_file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Extract text from file (WITH COLUMN-AWARE PARSING)
        logger.info(f"Extracting text from {file.filename} ({file_ext})")
        cv_text = await extract_text_from_file(str(temp_file_path))

        logger.info(f"Extracted {len(cv_text)} characters")
        logger.info(f"First 500 chars: {cv_text[:500]}")

        # Validate extracted text
        if not cv_text or len(cv_text) < 100:
            raise HTTPException(
                status_code=400,
                detail=f"Extracted text too short ({len(cv_text)} chars). File may be corrupted or empty."
            )

        # Initialize LLM for MVP extractors
        llm_mvp = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=os.getenv('OPENAI_API_KEY')
        )

        # STEP 1: Extract MVP data (Personal Info, Education, Work Experience)
        # Initialize token tracking
        mvp_total_tokens = 0
        mvp_model = "gpt-4"

        try:
            logger.info("Extracting personal info...")
            result = await extract_personal_info_simple(cv_text, llm_mvp)
            personal_info = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            mvp_model = result["usage"]["model"]
            logger.info(f"Personal info extracted: {personal_info.get('full_name', 'N/A')} [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract personal info: {e}")
            personal_info = None

        try:
            logger.info("Extracting education...")
            result = await extract_education_simple(cv_text, llm_mvp)
            education = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"Education extracted: {len(education)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract education: {e}")
            education = []

        try:
            logger.info("Extracting work experience...")
            result = await extract_work_experience_simple(cv_text, llm_mvp)
            work_experience = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"Work experience extracted: {len(work_experience)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract work experience: {e}")
            work_experience = []

        try:
            logger.info("Extracting languages...")
            result = await extract_languages_simple(cv_text, llm_mvp)
            languages = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"Languages extracted: {len(languages)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract languages: {e}")
            languages = []

        try:
            logger.info("Extracting certifications...")
            result = await extract_certifications_simple(cv_text, llm_mvp)
            certifications = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"Certifications extracted: {len(certifications)} entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract certifications: {e}")
            certifications = []

        try:
            logger.info("Extracting domain knowledge...")
            result = await extract_domain_knowledge(cv_text, llm_mvp)
            domain_knowledge = result["data"]
            mvp_total_tokens += result["usage"]["total_tokens"]
            logger.info(f"Domain knowledge extracted: {sum(len(v) for v in domain_knowledge.values())} total entries [{result['usage']['total_tokens']} tokens]")
        except Exception as e:
            logger.error(f"Failed to extract domain knowledge: {e}")
            domain_knowledge = {}

        logger.info(f"✅ MVP extraction complete: {mvp_total_tokens} total tokens from 6 functions")

        # STEP 2: Get analysis instance for skills/role
        try:
            logger.info("Getting AnalysisCV instance...")
            analysis = get_analysis_instance()
            logger.info("AnalysisCV instance created successfully")
        except Exception as e:
            logger.error(f"Failed to get AnalysisCV instance: {e}", exc_info=True)
            raise

        # STEP 3: Run AI analysis (skills + role)
        try:
            logger.info(f"Running AI analysis (which={which}, parallel={parallel})")
            result = await analysis.run(
                cv_text=cv_text,
                parallel=parallel,
                which=which
            )
            logger.info(f"AI analysis completed. Result keys: {list(result.keys())}")

            # Log errors if present
            if "errors" in result:
                logger.error(f"❌ ERRORS OCCURRED DURING ANALYSIS:")
                for key, error in result["errors"].items():
                    logger.error(f"   {key}: {error}")

        except Exception as e:
            logger.error(f"AI analysis failed: {e}", exc_info=True)
            # Return partial results with error
            result = {"skills": None, "role": None, "error": str(e)}

        # Calculate processing time
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()

        logger.info(f"Analysis complete in {processing_time:.2f}s")

        # Handle case where errors occurred - extract skills/role safely
        skills_data = result.get("skills")
        role_data = result.get("role")

        # If errors dict exists, skills/role might be None
        if skills_data:
            skills_count = len(skills_data.get('extracted_skills', []))
            logger.info(f"Skills extracted: {skills_count}")
        else:
            logger.warning("Skills extraction failed or returned None")

        if role_data:
            role_name = role_data.get('matched_sub_role', 'N/A')
            logger.info(f"Role identified: {role_name}")
        else:
            logger.warning("Role identification failed or returned None")

        # Extract token tracking data from result (AnalysisCV for skills/role)
        skills_role_tokens = result.get("tokens_used", 0)
        skills_role_cost = result.get("extraction_cost", 0.0)
        token_breakdown = result.get("token_breakdown", {})

        # Combine MVP tokens + Skills/Role tokens
        total_tokens = mvp_total_tokens + skills_role_tokens

        # Calculate total cost using imported calculate_cost function
        mvp_prompt_tokens = int(mvp_total_tokens * 0.9) if mvp_total_tokens > 0 else 0
        mvp_completion_tokens = int(mvp_total_tokens * 0.1) if mvp_total_tokens > 0 else 0
        mvp_cost = calculate_cost(mvp_model, mvp_prompt_tokens, mvp_completion_tokens)

        extraction_cost = mvp_cost + skills_role_cost

        # Log token usage
        logger.info(f"Token usage breakdown:")
        logger.info(f"  - MVP functions: {mvp_total_tokens} tokens, ${mvp_cost:.6f}")
        logger.info(f"  - Skills/Role (AnalysisCV): {skills_role_tokens} tokens, ${skills_role_cost:.6f}")
        logger.info(f"  - TOTAL: {total_tokens} tokens, ${extraction_cost:.6f}")
        if token_breakdown:
            logger.info(f"  - Token breakdown: {token_breakdown}")

        # 🔍 LOG: JSON data being sent to Node.js
        logger.info(f"📤 [PYTHON → NODE.JS] Sending JSON response:")
        logger.info(f"   llm_tokens_used: {total_tokens if total_tokens > 0 else None}")
        logger.info(f"   extraction_cost: {extraction_cost if extraction_cost > 0 else None}")
        logger.info(f"   llm_model_used: {mvp_model}")
        logger.info(f"   extracted_text length: {len(cv_text)} chars")

        return AnalysisResponse(
            success=True,
            filename=file.filename,
            file_size_bytes=len(content),
            processing_time=processing_time,
            extraction_date=end_time.isoformat(),

            # MVP Data
            personal_info=personal_info,
            education=education,
            work_experience=work_experience,
            languages=languages,
            certifications=certifications,
            domain_knowledge=domain_knowledge,

            # AI Analysis Data (may be None if errors occurred)
            skills=skills_data,
            role=role_data,

            # Raw Text and Token Metrics (combined MVP + AnalysisCV)
            extracted_text=cv_text,
            llm_tokens_used=total_tokens if total_tokens > 0 else None,
            extraction_cost=extraction_cost if extraction_cost > 0 else None,
            llm_model_used=mvp_model,  # Model used by MVP extractors (gpt-4)

            # Include error message if present
            error=result.get("error")
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"CV file analysis failed: {str(e)}"
        )
    finally:
        # Cleanup temp file
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@router.post("/analyze-file-async")
async def analyze_cv_file_async(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    extraction_id: str = Form(...),
    parallel: bool = Form(True),
    which: str = Form("both")
):
    """
    Analyze CV from uploaded file - ASYNC VERSION (responds immediately)

    This endpoint returns immediately after saving the file, then processes
    the CV in the background. Results are written directly to the database.

    This solves the Railway timeout issue where long-running HTTP requests
    (3-5 minutes for CV processing) get disconnected after 2.5 minutes.

    Args:
        background_tasks: FastAPI background tasks manager
        file: Uploaded CV file
        extraction_id: UUID from cv_extractions table
        parallel: Run skills and role extraction in parallel
        which: What to extract - "skills", "role", or "both"

    Returns:
        Immediate response with extraction_id (HTTP 200 in < 1 second)

    Example:
        ```bash
        curl -X POST "http://localhost:8001/api/v1/cv-analyzer/analyze-file-async" \
          -F "file=@cv.pdf" \
          -F "extraction_id=1894c066-32ee-4a97-b5ca-48412008f387" \
          -F "parallel=true" \
          -F "which=both"
        ```

    Status Flow in Database:
        1. pending (before this call)
        2. processing (background task starts)
        3. extracted (background task completes) OR failed (on error)
        4. importing (Node.js worker imports data)
        5. completed (Node.js worker finishes)
    """
    try:
        # Validate file type
        allowed_extensions = ['.pdf', '.docx', '.doc', '.txt']
        file_ext = Path(file.filename).suffix.lower()

        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file_ext} not supported. Allowed: {allowed_extensions}"
            )

        # Save uploaded file to persistent location
        temp_dir = Path("/tmp/cv_uploads")
        temp_dir.mkdir(exist_ok=True)

        # Use extraction_id in filename for traceability
        temp_file_path = temp_dir / f"cv_{extraction_id}_{file.filename}"

        logger.info(f"[ASYNC {extraction_id}] Saving uploaded file: {file.filename}")

        with open(temp_file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        file_size_mb = len(content) / (1024 * 1024)
        logger.info(f"[ASYNC {extraction_id}] File saved: {file_size_mb:.2f} MB")

        # Add background task (runs AFTER response is sent)
        background_tasks.add_task(
            process_cv_in_background,
            str(temp_file_path),
            extraction_id,
            parallel,
            which
        )

        logger.info(f"[ASYNC {extraction_id}] ✅ Background task queued, returning immediately")

        # Return immediately (< 1 second)
        return {
            "success": True,
            "extraction_id": extraction_id,
            "filename": file.filename,
            "file_size_mb": round(file_size_mb, 2),
            "message": "CV upload successful. Processing started in background.",
            "status": "processing",
            "note": "Poll /api/cv/extraction-status/{extraction_id} to check progress"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[ASYNC {extraction_id}] Failed to queue background task: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start CV processing: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """
    Health check endpoint for CV analyzer service

    Returns:
        Status of the service and dependencies
    """
    try:
        # Check if analysis instance can be created
        analysis = get_analysis_instance()

        return {
            "status": "healthy",
            "service": "cv-analyzer",
            "qdrant_configured": True,
            "llm_configured": True,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "service": "cv-analyzer",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )


@router.get("/stats")
async def get_stats():
    """
    Get statistics about the CV analyzer system

    Returns:
        Configuration and collection info
    """
    try:
        analysis = get_analysis_instance()

        return {
            "collections": {
                "skills": "extended_descriptions_skills",
                "roles": "role_sub_role_vs"
            },
            "configuration": {
                "metadata_keys_skills": ["Skill"],
                "entity_key_skills": "Skill",
                "id_key_skills": "id",
                "metadata_keys_roles": ["sub_role"],
                "entity_key_roles": "sub_role",
                "id_key_roles": "id_sub_role"
            },
            "models": {
                "role_classification": "llm_class",
                "skills_extraction": "llm_class",
                "description_generation": "llm_desc",
                "vector_search": "llm_vector"
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get stats: {str(e)}"
        )


# Example usage in documentation
"""
# Example 1: Analyze CV text
curl -X POST "http://localhost:8001/api/v1/cv-analyzer/analyze-text" \
  -H "Content-Type: application/json" \
  -d '{
    "cv_text": "Software Developer Jr with 1.5 years experience in Java, Spring Boot...",
    "parallel": true,
    "which": "both"
  }'

# Example 2: Analyze CV file
curl -X POST "http://localhost:8001/api/v1/cv-analyzer/analyze-file" \
  -F "file=@cv_cristian.pdf" \
  -F "parallel=true" \
  -F "which=both"

# Example 3: Health check
curl http://localhost:8001/api/v1/cv-analyzer/health

# Example 4: Get stats
curl http://localhost:8001/api/v1/cv-analyzer/stats
"""
