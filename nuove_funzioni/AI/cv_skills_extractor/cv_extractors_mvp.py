"""
CV Extractors MVP - Simplified Version
Data: 30 Settembre 2025, 21:40

Extractors semplificati per MVP che estraggono:
- Personal Info (nome, email, telefono, location)
- Education (degree, institution, dates)
- Work Experience (company, title, dates, description)
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
# LLM Audit logging
from utils.llm_audit import log_llm_usage, extract_usage_from_response


def parse_json_safely(text: str) -> Optional[Dict]:
    """Parse JSON with fallback for malformed responses"""
    try:
        # Try direct JSON parse
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass

        # Try to find JSON object in text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except:
                pass

    return None


async def extract_personal_info_simple(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Extract comprehensive personal information from CV

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns:
        {
            "full_name": str,
            "email": str,
            "phone": str,
            "location": str,  # city, country
            "date_of_birth": str,  # YYYY-MM-DD format
            "place_of_birth": str,
            "nationality": str,
            "marital_status": str,
            "personal_email": str,  # if different from work email
            "personal_phone": str,  # if different from work phone
            "linkedin_url": str,
            "github_url": str,
            "portfolio_url": str,
            "hobbies_interests": str,
            "volunteer_experience": str
        }
    """
    print(f"\n[EXTRACTOR DEBUG] 🎯 extract_personal_info_simple CALLED")
    print(f"[EXTRACTOR DEBUG] - tenant_id: {tenant_id}")
    print(f"[EXTRACTOR DEBUG] - employee_id: {employee_id}")
    print(f"[EXTRACTOR DEBUG] - cv_text length: {len(cv_text)}")
    print(f"[EXTRACTOR DEBUG] - llm model: {llm.model_name if hasattr(llm, 'model_name') else 'unknown'}")

    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract comprehensive personal information from the CV text.

Return ONLY valid JSON with these fields:
- full_name: person's full name
- email: primary email address
- phone: primary phone number (with country code if available)
- location: current city and country (e.g., "Roma, Italia")
- date_of_birth: birth date in YYYY-MM-DD format (e.g., "1990-05-15")
- place_of_birth: city/country of birth
- nationality: nationality or citizenship
- marital_status: marital status (single, married, etc.)
- personal_email: personal email if different from primary
- personal_phone: personal phone if different from primary
- linkedin_url: LinkedIn profile URL
- github_url: GitHub profile URL
- portfolio_url: personal website or portfolio URL
- hobbies_interests: hobbies, interests, or personal activities (as text)
- volunteer_experience: volunteer work or community service (as text)

If a field is not found in the CV, use null.
Do not include any explanation, only the JSON object.
Be precise with date format YYYY-MM-DD."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON with complete personal info:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text[:3000]})  # Limit to first 3000 chars
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        # Log to LLM audit (async, non-blocking)
        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_personal_info",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Log failure
        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_personal_info",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        # Re-raise the exception to maintain existing error handling
        raise

    if not result:
        result = {
            "full_name": None,
            "email": None,
            "phone": None,
            "location": None,
            "date_of_birth": None,
            "place_of_birth": None,
            "nationality": None,
            "marital_status": None,
            "personal_email": None,
            "personal_phone": None,
            "linkedin_url": None,
            "github_url": None,
            "portfolio_url": None,
            "hobbies_interests": None,
            "volunteer_experience": None
        }

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_education_simple(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Extract simplified education history

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns list of:
        {
            "degree_name": str,
            "institution_name": str,
            "start_date": str (YYYY-MM or YYYY),
            "end_date": str (YYYY-MM or YYYY),
            "is_current": bool
        }
    """
    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract education history from the CV text.

Return ONLY valid JSON array with education entries. Each entry should have:
- degree_name: name of degree/qualification
- institution_name: name of school/university
- start_date: start date in format YYYY-MM or YYYY
- end_date: end date in format YYYY-MM or YYYY (null if current)
- is_current: boolean, true if currently studying

Return empty array [] if no education found.
Do not include any explanation, only the JSON array."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON array with education:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text})
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_education",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_education",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        raise

    if not result or not isinstance(result, list):
        # Try to extract array from dict
        if isinstance(result, dict) and 'education' in result:
            result = result['education']
        else:
            result = []

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_work_experience_simple(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Extract simplified work experience

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns list of:
        {
            "company_name": str,
            "job_title": str,
            "start_date": str (YYYY-MM or YYYY),
            "end_date": str (YYYY-MM or YYYY),
            "is_current": bool,
            "description": str
        }
    """
    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract work experience from the CV text.

Return ONLY valid JSON array with work experience entries. Each entry should have:
- company_name: name of company
- job_title: job title/position
- start_date: start date in format YYYY-MM or YYYY
- end_date: end date in format YYYY-MM or YYYY (null if current)
- is_current: boolean, true if currently working there
- description: brief description of role and responsibilities

Return empty array [] if no work experience found.
Do not include any explanation, only the JSON array."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON array with work experience:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text})
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_work_experience",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_work_experience",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        raise

    if not result or not isinstance(result, list):
        # Try to extract array from dict
        if isinstance(result, dict) and 'work_experience' in result:
            result = result['work_experience']
        elif isinstance(result, dict) and 'experience' in result:
            result = result['experience']
        else:
            result = []

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_languages_simple(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Extract languages from CV

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns list of:
        {
            "language": str (language name),
            "proficiency": str (Native, Fluent, Professional, Intermediate, Basic)
        }
    """
    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract language skills from the CV text.

IMPORTANT: Recognize BOTH formats:
1. Text-based: "English - Fluent", "Spanish (Native)"
2. CEF Table format: Language name followed by levels (A1/A2/B1/B2/C1/C2)

CEF Level Mapping to Proficiency:
- A1, A2 → "Basic"
- B1 → "Intermediate"
- B2 → "Professional"
- C1, C2 → "Fluent"
- Native/Madrelingua/Mother tongue → "Native"

Common table patterns to recognize:
- "INGLESE B2 C1 B2 B2 B2" → English, highest level C1 → "Fluent"
- "FRANCESE A2 A2 A1 A1 A2" → French, highest level A2 → "Basic"
- "ITALIANO C2" → Italian, level C2 → "Fluent"

When you see CEF levels, take the HIGHEST level for that language.

Return ONLY valid JSON array with language entries. Each entry should have:
- language: name of the language (e.g., "English", "Italian", "Spanish")
- proficiency: one of: "Native", "Fluent", "Professional", "Intermediate", "Basic"
- cef_level: (optional) highest CEF level if found (e.g., "C1", "B2", "A2")

Examples:
Input: "INGLESE B2 C1 B2 B2 B2"
Output: [{{"language": "English", "proficiency": "Fluent", "cef_level": "C1"}}]

Input: "English - Professional working proficiency"
Output: [{{"language": "English", "proficiency": "Professional"}}]

Input: "Italiano (madrelingua)"
Output: [{{"language": "Italian", "proficiency": "Native"}}]

Return empty array [] if no languages found.
Do not include any explanation, only the JSON array."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON array with languages:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text[:3000]})
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_languages",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_languages",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        raise

    if not result or not isinstance(result, list):
        # Try to extract array from dict
        if isinstance(result, dict) and 'languages' in result:
            result = result['languages']
        else:
            result = []

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_certifications_simple(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Extract certifications from CV

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns list of:
        {
            "certification_name": str,
            "issuing_organization": str,
            "issue_date": str (YYYY-MM or YYYY, null if not specified),
            "expiry_date": str (YYYY-MM or YYYY, null if not specified or no expiry)
        }
    """
    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract certifications from the CV text.

Return ONLY valid JSON array with certification entries. Each entry should have:
- certification_name: full name of the certification
- issuing_organization: organization that issued the certification (e.g., "Oracle", "Microsoft", "AWS")
- issue_date: date when certification was issued (YYYY-MM or YYYY format, null if not specified)
- expiry_date: expiration date (YYYY-MM or YYYY format, null if not specified or no expiry)

Return empty array [] if no certifications found.
Do not include any explanation, only the JSON array."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON array with certifications:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text[:4000]})
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_certifications",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_certifications",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        raise

    if not result or not isinstance(result, list):
        # Try to extract array from dict
        if isinstance(result, dict) and 'certifications' in result:
            result = result['certifications']
        else:
            result = []

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_domain_knowledge(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Extract domain-specific knowledge and transversal competencies from work experience

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns dict with:
        industry_domains: List[str] - Banking, Healthcare, Retail, etc.
        standards_protocols: List[str] - SEPA, PSD2, GDPR, ISO27001, etc.
        business_processes: List[str] - Payment processing, KYC, etc.
        client_sectors: List[str] - Public sector, Finance, etc.
    """
    start_time = datetime.now()
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """You are a CV parser assistant. Extract domain knowledge and transversal competencies from work experience descriptions.

Focus on identifying:

1. **Industry Domains** (settori industriali):
   - Banking, Financial Services, Insurance
   - Healthcare, Pharmaceuticals
   - Retail, E-commerce
   - Telecommunications, Media
   - Automotive, Manufacturing
   - Public Administration, Government
   - Energy, Utilities
   - Travel, Hospitality
   - Education, Research

2. **Standards & Protocols** (standard e protocolli):
   - Payment: SEPA, SWIFT, PSD2, PCI-DSS, FATCA
   - Compliance: GDPR, ISO 27001, SOC 2, HIPAA, Basel III
   - Financial: MiFID II, IFRS, Solvency II
   - Technology: OAuth, SAML, OpenID, REST, SOAP
   - Industry-specific: HL7 (healthcare), EDIFACT (logistics)

3. **Business Processes** (processi aziendali):
   - Payment Processing, Money Transfer
   - KYC (Know Your Customer), AML (Anti Money Laundering)
   - Credit Scoring, Risk Assessment
   - Supply Chain Management
   - Customer Onboarding, Digital Identity
   - Fraud Detection, Security Monitoring
   - Data Migration, System Integration

4. **Client Sectors** (settori clienti):
   - Central Banks, Commercial Banks
   - Insurance Companies
   - Fintech Startups
   - Government Agencies
   - Multinational Corporations
   - SMEs (Small-Medium Enterprises)

Examples to extract from text:

Example 1: "Sviluppo sistema pagamenti SEPA per Intesa Sanpaolo"
→ industry_domains: ["Banking"], standards_protocols: ["SEPA"], client_sectors: ["Commercial Banks"]

Example 2: "Implementazione modulo GDPR per cliente healthcare"
→ industry_domains: ["Healthcare"], standards_protocols: ["GDPR"]

Example 3: "Piattaforma e-commerce con compliance PCI-DSS per retailer"
→ industry_domains: ["E-commerce", "Retail"], standards_protocols: ["PCI-DSS"]

Example 4: "Sistema KYC/AML per banca centrale"
→ business_processes: ["KYC", "AML"], client_sectors: ["Central Banks"]

Return ONLY valid JSON with these keys:
{{
  "industry_domains": [...],
  "standards_protocols": [...],
  "business_processes": [...],
  "client_sectors": [...]
}}

Return empty arrays if nothing found. Be specific and extract exact names mentioned.
Do not include explanations, only JSON."""),
        ("user", "CV TEXT:\n{cv_text}\n\nReturn JSON with domain knowledge:")
    ])

    chain = prompt_template | llm

    try:
        response = await chain.ainvoke({"cv_text": cv_text})
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        # Extract usage data
        usage_data = extract_usage_from_response(response)
        prompt_tokens = 0
        completion_tokens = 0

        if usage_data:
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)

        total_tokens = prompt_tokens + completion_tokens

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_domain_knowledge",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=usage_data,
                status="success",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None
            )

        result = parse_json_safely(response.content)

    except Exception as e:
        response_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        if tenant_id:
            await log_llm_usage(
                tenant_id=tenant_id,
                operation_type="cv_extraction_domain_knowledge",
                provider="openai",
                model=llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
                usage_data=None,
                status="failed",
                response_time_ms=response_time_ms,
                entity_type="employee" if employee_id else None,
                entity_id=str(employee_id) if employee_id else None,
                error_message=str(e)
            )

        raise

    if not result or not isinstance(result, dict):
        result = {
            "industry_domains": [],
            "standards_protocols": [],
            "business_processes": [],
            "client_sectors": []
        }
    else:
        # Ensure all keys exist with default empty arrays
        result = {
            "industry_domains": result.get("industry_domains", []),
            "standards_protocols": result.get("standards_protocols", []),
            "business_processes": result.get("business_processes", []),
            "client_sectors": result.get("client_sectors", [])
        }

    # Return BOTH data AND token usage
    return {
        "data": result,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "model": llm.model_name if hasattr(llm, 'model_name') else "gpt-4"
        }
    }


async def extract_cv_mvp(
    cv_text: str,
    llm: ChatOpenAI,
    tenant_id: Optional[int] = None,
    employee_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Main MVP extraction function
    Extracts core sections: personal info, education, work experience, languages, certifications

    Args:
        cv_text: Full CV text
        llm: ChatOpenAI instance
        tenant_id: Tenant ID for LLM audit logging (optional)
        employee_id: Employee ID for LLM audit logging (optional)

    Returns:
        {
            "personal_info": {...},
            "education": [...],
            "work_experience": [...],
            "languages": [...],
            "certifications": [...],
            "domain_knowledge": {...},
            "extraction_date": str,
            "mvp_version": str,
            "model_used": str
        }
    """
    start_time = datetime.now()

    # Extract sections sequentially (each logs to LLM audit)
    personal_info = await extract_personal_info_simple(cv_text, llm, tenant_id, employee_id)
    education = await extract_education_simple(cv_text, llm, tenant_id, employee_id)
    work_experience = await extract_work_experience_simple(cv_text, llm, tenant_id, employee_id)
    languages = await extract_languages_simple(cv_text, llm, tenant_id, employee_id)
    certifications = await extract_certifications_simple(cv_text, llm, tenant_id, employee_id)
    domain_knowledge = await extract_domain_knowledge(cv_text, llm, tenant_id, employee_id)

    processing_time = (datetime.now() - start_time).total_seconds()

    return {
        "personal_info": personal_info,
        "education": education,
        "work_experience": work_experience,
        "languages": languages,
        "certifications": certifications,
        "domain_knowledge": domain_knowledge,  # NEW
        "extraction_date": datetime.now().isoformat(),
        "processing_time": processing_time,
        "model_used": llm.model_name if hasattr(llm, 'model_name') else "gpt-4",
        "mvp_version": "1.2"  # Updated version with domain knowledge
    }


def format_date_for_db(date_str: Optional[str]) -> Optional[str]:
    """
    Format date string to YYYY-MM-DD for database
    Accepts: YYYY, YYYY-MM, YYYY-MM-DD
    """
    if not date_str:
        return None

    # Clean the date string
    date_str = str(date_str).strip()

    # YYYY format
    if re.match(r'^\d{4}$', date_str):
        return f"{date_str}-01-01"

    # YYYY-MM format
    if re.match(r'^\d{4}-\d{2}$', date_str):
        return f"{date_str}-01"

    # YYYY-MM-DD format (already correct)
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str

    return None
