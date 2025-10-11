"""
LLM Audit Utility

Centralized logging for all LLM API calls to railway.public.llm_usage_logs
via Node.js backend internal endpoint.

Usage:
    from utils.llm_audit import log_llm_usage

    # In async context
    await log_llm_usage(
        tenant_id=1,
        operation_type="cv_extraction_personal_info",
        provider="openai",
        model="gpt-4",
        usage_data=response.response_metadata.get('token_usage', {}),
        status="success",
        response_time_ms=1250,
        entity_type="employee",
        entity_id="123"
    )
"""

import httpx
import os
from typing import Dict, Any, Optional
from datetime import datetime


# Model pricing (per 1K tokens) - Updated October 2025
MODEL_PRICING = {
    "gpt-4o": {
        "input": 0.0025 / 1000,   # $0.0025 per 1K input tokens
        "output": 0.010 / 1000    # $0.010 per 1K output tokens
    },
    "gpt-4": {
        "input": 0.03 / 1000,
        "output": 0.06 / 1000
    },
    "gpt-4o-mini": {
        "input": 0.00015 / 1000,
        "output": 0.0006 / 1000
    },
    "gpt-3.5-turbo": {
        "input": 0.0005 / 1000,
        "output": 0.0015 / 1000
    },
    "claude-3-opus": {
        "input": 0.015 / 1000,
        "output": 0.075 / 1000
    },
    "claude-3-sonnet": {
        "input": 0.003 / 1000,
        "output": 0.015 / 1000
    },
    "claude-3-haiku": {
        "input": 0.00025 / 1000,
        "output": 0.00125 / 1000
    }
}


def calculate_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int
) -> float:
    """
    Calculate estimated cost based on model pricing

    Args:
        model: Model name (e.g., "gpt-4", "gpt-4o-mini")
        prompt_tokens: Number of input tokens
        completion_tokens: Number of output tokens

    Returns:
        Estimated cost in USD
    """
    pricing = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4"])  # Fallback to gpt-4
    cost = (prompt_tokens * pricing["input"]) + (completion_tokens * pricing["output"])
    return round(cost, 6)


async def log_llm_usage(
    tenant_id: int,
    operation_type: str,
    provider: str,
    model: str,
    usage_data: Optional[Dict[str, Any]],
    status: str,
    response_time_ms: int,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    error_message: Optional[str] = None
) -> bool:
    """
    Log LLM usage to Node.js backend internal endpoint

    Args:
        tenant_id: Tenant ID
        operation_type: Type of operation (e.g., "cv_extraction_personal_info")
        provider: LLM provider ("openai" or "anthropic")
        model: Model name (e.g., "gpt-4", "gpt-4o-mini")
        usage_data: Dict with 'prompt_tokens', 'completion_tokens', 'total_tokens'
                    (from response.response_metadata['token_usage'])
        status: "success", "failed", "timeout", or "rate_limited"
        response_time_ms: Response time in milliseconds
        entity_type: Optional entity type ("employee", "assessment", etc.)
        entity_id: Optional entity ID
        error_message: Optional error message if status is "failed"

    Returns:
        True if logged successfully, False otherwise
    """
    print(f"\n[LLM AUDIT DEBUG] 🔍 log_llm_usage() CALLED")
    print(f"[LLM AUDIT DEBUG] - tenant_id: {tenant_id}")
    print(f"[LLM AUDIT DEBUG] - operation_type: {operation_type}")
    print(f"[LLM AUDIT DEBUG] - provider: {provider}, model: {model}")
    print(f"[LLM AUDIT DEBUG] - status: {status}")
    print(f"[LLM AUDIT DEBUG] - usage_data: {usage_data}")

    try:
        # Extract token counts
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0

        if usage_data:
            # Handle different response formats
            prompt_tokens = usage_data.get('input_tokens') or usage_data.get('prompt_tokens', 0)
            completion_tokens = usage_data.get('output_tokens') or usage_data.get('completion_tokens', 0)
            total_tokens = usage_data.get('total_tokens', prompt_tokens + completion_tokens)

        print(f"[LLM AUDIT DEBUG] - Extracted tokens: prompt={prompt_tokens}, completion={completion_tokens}, total={total_tokens}")

        # Calculate cost
        estimated_cost = calculate_cost(model, prompt_tokens, completion_tokens)
        print(f"[LLM AUDIT DEBUG] - Estimated cost: ${estimated_cost:.6f}")

        # Prepare payload
        payload = {
            "tenant_id": tenant_id,
            "operation_type": operation_type,
            "provider": provider,
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "estimated_cost": estimated_cost,
            "status": status,
            "response_time_ms": response_time_ms,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "error_message": error_message
        }

        # Get Node.js backend URL from environment
        nodejs_url = os.getenv("NODEJS_BACKEND_URL", "http://localhost:3000")
        endpoint = f"{nodejs_url}/api/internal/llm-usage-log"

        print(f"[LLM AUDIT DEBUG] - Sending POST to: {endpoint}")
        print(f"[LLM AUDIT DEBUG] - Payload: {payload}")

        # Send POST request
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(endpoint, json=payload)
            print(f"[LLM AUDIT DEBUG] - Response status: {response.status_code}")

            if response.status_code == 201:
                print(f"[LLM Audit] ✅ Logged {operation_type}: {total_tokens} tokens, ${estimated_cost:.6f}")
                return True
            else:
                print(f"[LLM Audit] ⚠️ Failed to log (HTTP {response.status_code}): {response.text}")
                return False

    except httpx.TimeoutException:
        print(f"[LLM Audit] ⏱️ Timeout logging {operation_type} - continuing anyway")
        return False
    except Exception as e:
        # Silent fail - don't break the main flow
        print(f"[LLM Audit] ❌ Error logging {operation_type}: {e}")
        return False


def extract_usage_from_response(response: Any) -> Optional[Dict[str, Any]]:
    """
    Extract usage data from LangChain response

    Handles different LangChain response formats:
    - response.response_metadata['token_usage'] (OpenAI format)
    - response.usage_metadata (LangChain 0.3+)

    Args:
        response: LangChain response object

    Returns:
        Dict with token usage data or None if not available
    """
    try:
        # Try response_metadata (OpenAI format)
        if hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            return response.response_metadata['token_usage']

        # Try usage_metadata (LangChain 0.3+)
        if hasattr(response, 'usage_metadata'):
            return response.usage_metadata

        # No usage data found
        return None

    except Exception:
        return None
