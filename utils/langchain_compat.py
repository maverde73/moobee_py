"""
LangChain compatibility layer for PydanticOutputParser
Handles import differences between langchain versions
Date: 11 October 2025
"""

try:
    # Try new import path (langchain >= 0.1.0)
    from langchain.output_parsers import PydanticOutputParser
except ImportError:
    try:
        # Try old import path (langchain_core)
        from langchain_core.output_parsers import PydanticOutputParser
    except ImportError:
        # Fallback: create a dummy implementation
        from typing import Any
        from pydantic import BaseModel

        class PydanticOutputParser:
            """Fallback PydanticOutputParser implementation"""
            def __init__(self, pydantic_object: type[BaseModel]):
                self.pydantic_object = pydantic_object

            def parse(self, text: str) -> BaseModel:
                import json
                data = json.loads(text)
                return self.pydantic_object(**data)

            def get_format_instructions(self) -> str:
                return f"Please provide output in JSON format matching the schema: {self.pydantic_object.schema_json()}"

__all__ = ["PydanticOutputParser"]
