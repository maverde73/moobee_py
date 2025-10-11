import asyncio
from AI.add_skills.ingestion_skills import augment_existing_with_scoring
from AI.pydantic_models import TechSkillSynonyms
from AI.prompts import prompt_more_professional_nodesc

async def main():
    report = await augment_existing_with_scoring( skill_ids=[1811],
        generate_synonyms=True,
        prompt_more_professional_nodesc=prompt_more_professional_nodesc,
        TechSkillSynonyms=TechSkillSynonyms)
    return report
asyncio.run(main())