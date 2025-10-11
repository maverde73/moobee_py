#!/usr/bin/env python3
"""
Test fix per l'estrazione skills con output JSON forzato
"""

import asyncio
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import PydanticOutputParser
from AI.cv_skills_extractor.pydantic_models import ExtractionData
from AI.cv_skills_extractor.prompts import prompt_template_general_english
from AI.core.AI_core_chat import AsyncSimpleChain

async def test():
    print("🔧 Test estrazione con output JSON strutturato...")

    # Crea LLM con response_format JSON
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.4,
        api_key=os.getenv('OPENAI_API_KEY')
    )

    # Parser per ExtractionData
    parser = PydanticOutputParser(pydantic_object=ExtractionData)

    # Crea chain con output strutturato
    chain = AsyncSimpleChain(
        llm=llm,
        prompt_str=prompt_template_general_english,
        parser=parser,
        pydantic_class=ExtractionData,
        outputstructured=True,
        template_format="f-string"
    )

    cv_text = """
    Sono un Software Developer con esperienza in:
    - Python (5 anni di esperienza)
    - JavaScript e React
    - Node.js per backend development
    - SQL e database relazionali
    - Docker per containerizzazione
    - Kubernetes per orchestrazione
    - Git per version control
    - Agile/Scrum methodologies
    - Team collaboration
    - Problem solving
    """

    print(f"\n📝 CV di test: {len(cv_text)} caratteri")

    try:
        print("\n⏳ Chiamata chain con output strutturato...")
        result = await chain({"text": cv_text})

        print("\n📊 Risultato:")
        print(f"  - Tipo risultato: {type(result)}")
        print(f"  - Chiavi: {list(result.keys())}")

        if 'skills' in result:
            skills = result['skills']
            print(f"\n✅ Skills estratte: {len(skills)}")
            for i, skill in enumerate(skills[:10], 1):
                if isinstance(skill, dict):
                    print(f"  {i}. {skill.get('skill_name', 'N/A')} ({skill.get('skill_type', 'N/A')})")
                else:
                    print(f"  {i}. {skill.skill_name} ({skill.skill_type})")
        else:
            print(f"\n⚠️ Nessuna skill nel risultato")

        # Check for errors
        if 'error' in result:
            print(f"\n❌ Errore: {result['error']}")
            print(f"  Messaggio: {result.get('error_message', 'N/A')}")

    except Exception as e:
        import traceback
        print(f"\n❌ Errore: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())