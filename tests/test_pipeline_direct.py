#!/usr/bin/env python3
"""
Test diretto della pipeline cv_skills_extractor
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from AI.cv_skills_extractor.cv_pipelines import CVSkillsPipeline
from AI.llm_factory import make_chat

async def test():
    print("🔧 Inizializzazione pipeline...")

    try:
        pipeline = CVSkillsPipeline(
            llm_extract=make_chat("gpt-4o-mini", temperature=0.4),
            llm_desc=make_chat("gpt-4o-mini", temperature=0.4),
            llm_vector=make_chat("gpt-4o-mini", temperature=0.0),
            collection_name="skills",
            id_key="id",
            entity_key="Skill",
            metadata_keys=["NameKnown_Skill"],
            extractor_concurrency=6,
            desc_batch_size=150,
            vector_k=5
        )
        print("✅ Pipeline inizializzata")
    except Exception as e:
        print(f"❌ Errore inizializzazione: {e}")
        return

    cv_text = """
    Sono un Software Developer con esperienza in:
    - Python
    - JavaScript
    - React
    - Node.js
    - SQL
    - Docker
    """

    print(f"\n📝 Test con CV di {len(cv_text)} caratteri")

    try:
        print("⏳ Chiamata pipeline.run()...")
        result = await pipeline.run(cv_text)

        print(f"\n📊 Risultato:")
        print(f"  - Chiavi: {list(result.keys())}")
        print(f"  - Skills estratte: {len(result.get('extracted_skills', []))}")

        if result.get('extracted_skills'):
            print(f"\n  Skills trovate:")
            for skill in result['extracted_skills'][:5]:
                print(f"    - {skill}")
        else:
            print(f"\n  ⚠️ Nessuna skill estratta")

        # Mostra tutto il risultato per debug
        print(f"\n🔍 Debug completo:")
        import json
        print(json.dumps(result, indent=2, default=str)[:1000])

    except Exception as e:
        import traceback
        print(f"\n❌ Errore nella pipeline: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())