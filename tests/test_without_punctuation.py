#!/usr/bin/env python3
"""
Test estrazione skills SENZA punctuation model
"""

import asyncio
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from AI.llm_factory import make_chat
from AI.cv_skills_extractor.skills_extractor import SkillsExtractor
from AI.cv_skills_extractor.pydantic_models import ExtractionData
from AI.cv_skills_extractor.prompts import prompt_template_general_english

async def test():
    print("🔧 Test estrazione skills SENZA punctuation model...")

    # Crea extractor SENZA punctuation model
    extractor = SkillsExtractor(
        llm=make_chat("gpt-4o-mini", temperature=0.4),
        prompt_str=prompt_template_general_english,
        pydantic_class=ExtractionData,
        parser=None,  # Importante: None per usare with_structured_output
        use_punctuation_model=False,  # DISABILITATO
        word_chunk_size=300,  # Chunk a parole invece di frasi
        word_overlap=10,
        concurrency=6,
    )

    cv_text = """
    Sono un Full Stack Developer con esperienza in Python, Django, FastAPI,
    JavaScript, React, Docker, Kubernetes. Ho lavorato come Web Developer per 5 anni.
    Competenze: SQL, PostgreSQL, MongoDB, Redis, Git, Linux, AWS.
    """

    print(f"\n📝 CV di test: {len(cv_text)} caratteri")
    print("\n⏳ Estrazione skills in corso (SENZA punctuation model)...")

    try:
        # Estrai skills
        chunks = await extractor.process(cv_text)

        print(f"\n✅ Chunks processati: {len(chunks)}")

        # Mostra primo chunk
        if chunks:
            print(f"\n🔍 Primo chunk:")
            print(f"  Testo: {chunks[0].get('text', 'N/A')[:100]}...")

        # Raccogli tutte le skills
        all_skills = []
        for chunk in chunks:
            if 'skills' in chunk:
                all_skills.extend(chunk['skills'])

        print(f"\n📊 Skills estratte totali: {len(all_skills)}")

        # Mostra le skills
        if all_skills:
            print("\n🎯 Skills estratte:")
            for i, skill in enumerate(all_skills[:20], 1):
                if hasattr(skill, 'skill_name'):
                    print(f"  {i:2}. {skill.skill_name:<25} ({skill.skill_type})")
                else:
                    print(f"  {i:2}. {skill}")
        else:
            print("\n⚠️ Nessuna skill estratta")

        print("\n✅ Test completato!")
        return all_skills

    except Exception as e:
        import traceback
        print(f"\n❌ Errore: {e}")
        traceback.print_exc()
        return []

if __name__ == "__main__":
    skills = asyncio.run(test())