#!/usr/bin/env python3
"""
Test del vector search con Qdrant
Data: 29 Settembre 2025, 21:42
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from AI.Rag.vector_search_simple import simple_vector_search


async def test_vector_search():
    """Test vector search for Angular skill"""

    print("🔍 Test Vector Search con Qdrant")
    print("  Collection: skills")
    print("  Query: Angular framework for web development")

    try:
        result = await simple_vector_search(
            query="Angular framework for web development",
            collection_name="extended_descriptions_skills",
            k=5
        )

        print(f"\n✅ Vector search completato!")
        print(f"  - Risultati trovati: {len(result['complete_results'])}")
        print(f"  - ID trovati: {len(result['identifiers'])}")

        if result['complete_results']:
            print("\n📊 Top 3 risultati:")
            for i, res in enumerate(result['complete_results'][:3], 1):
                score = res.get('score', 0)
                payload = res.get('payload', {})
                # I dati sono in metadata
                metadata = payload.get('metadata', {})
                if i == 1:
                    print(f"     Metadata keys: {list(metadata.keys())[:5]}")
                skill_name = metadata.get('Skill', metadata.get('skill', payload.get('page_content', 'N/A')[:50]))
                print(f"  {i}. {skill_name} (score: {score:.3f})")

        return True

    except Exception as e:
        print(f"\n❌ Errore: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(test_vector_search())
    sys.exit(0 if success else 1)