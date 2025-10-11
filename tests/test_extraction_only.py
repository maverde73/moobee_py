#!/usr/bin/env python3
"""
Test solo estrazione skills, senza vector search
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
from db.skills_roles.matching import match_skills_id

async def test():
    print("🔧 Test estrazione skills con CV completo...")

    # Crea extractor
    extractor = SkillsExtractor(
        llm=make_chat("gpt-4o-mini", temperature=0.4),
        prompt_str=prompt_template_general_english,
        pydantic_class=ExtractionData,
        parser=None,  # Importante: None per usare with_structured_output
        use_punctuation_model=True,
        concurrency=6,
    )

    cv_text = """
    Giovanni Rossi
    Senior Full Stack Developer con 8 anni di esperienza

    COMPETENZE TECNICHE:

    Linguaggi di programmazione:
    - Python (Django, FastAPI, Flask)
    - JavaScript/TypeScript (Node.js, Express)
    - Java (Spring Boot)
    - SQL (PostgreSQL, MySQL)

    Frontend:
    - React, Vue.js, Angular
    - HTML5, CSS3, SASS
    - Redux, Vuex
    - Webpack, Vite

    Backend & Database:
    - REST API, GraphQL
    - MongoDB, Redis
    - Docker, Kubernetes
    - AWS (EC2, S3, Lambda)

    Altri strumenti:
    - Git, GitLab CI/CD
    - Jenkins, CircleCI
    - Jira, Confluence
    - Linux, Bash scripting

    Soft Skills:
    - Leadership tecnica
    - Problem solving
    - Team collaboration
    - Agile/Scrum methodologies
    - Comunicazione efficace

    Lingue:
    - Italiano (madrelingua)
    - Inglese (fluente)
    - Spagnolo (base)
    """

    print(f"\n📝 CV di test: {len(cv_text)} caratteri")
    print("\n⏳ Estrazione skills in corso...")

    try:
        # Estrai skills
        chunks = await extractor.process(cv_text)

        print(f"\n✅ Chunks processati: {len(chunks)}")

        # Raccogli tutte le skills
        all_skills = []
        for chunk in chunks:
            if 'skills' in chunk:
                all_skills.extend(chunk['skills'])

        print(f"\n📊 Skills estratte totali: {len(all_skills)}")

        # Mostra le prime skills
        if all_skills:
            print("\n🎯 Alcune skills estratte:")
            for i, skill in enumerate(all_skills[:15], 1):
                if hasattr(skill, 'skill_name'):
                    print(f"  {i:2}. {skill.skill_name:<30} ({skill.skill_type})")
                else:
                    print(f"  {i:2}. {skill}")

        # Test matching con database
        print("\n🔍 Test matching con database...")
        skills_for_matching = []
        for skill in all_skills[:10]:  # Test solo le prime 10
            if hasattr(skill, 'skill_name'):
                skills_for_matching.append({
                    "skill_name": skill.skill_name,
                    "skill_synonyms": skill.skill_synonyms if hasattr(skill, 'skill_synonyms') else []
                })

        if skills_for_matching:
            matches = match_skills_id(skills_for_matching)
            matched = [m for m in matches if m.get('matched_skill')]
            print(f"  - Skills inviate al match: {len(skills_for_matching)}")
            print(f"  - Skills trovate nel DB: {len(matched)}")

            if matched:
                print("\n  Matches trovati:")
                for match in matched[:5]:
                    print(f"    • {match['skill_name']} → {match['matched_skill']} (ID: {match.get('matched_id')})")

        print("\n✅ Test completato con successo!")

    except Exception as e:
        import traceback
        print(f"\n❌ Errore: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())