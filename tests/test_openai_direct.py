#!/usr/bin/env python3
"""Test diretto OpenAI per estrazione skills"""

import os
import asyncio
from dotenv import load_dotenv
load_dotenv()

from openai import AsyncOpenAI

async def test():
    client = AsyncOpenAI(api_key=os.getenv('OPENAI_API_KEY'))

    prompt = """
    Extract technical skills from this CV text. Return a JSON with skills array.

    Text: Python developer con esperienza in Java, SQL, Docker, Kubernetes

    Return JSON format:
    {"skills": [{"skill_name": "...", "skill_type": "..."}]}
    """

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_tokens=200
    )

    print("OpenAI Response:")
    print(response.choices[0].message.content)

asyncio.run(test())