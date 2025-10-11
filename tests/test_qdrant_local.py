#!/usr/bin/env python3
"""
Test Qdrant con modalità in-memory per sviluppo locale
"""

import asyncio
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
import numpy as np

def test_qdrant_memory():
    """Test Qdrant in modalità in-memory"""
    print("🔧 Test Qdrant in modalità in-memory (locale)...")

    try:
        # Crea client Qdrant in-memory
        client = QdrantClient(":memory:")
        print("✅ Client Qdrant in-memory creato!")

        # Crea collezione di test
        collection_name = "skills_test"
        vector_size = 1536  # text-embedding-3-small

        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )
        print(f"✅ Collezione '{collection_name}' creata")

        # Aggiungi alcuni punti di test
        points = []
        skills = [
            {"id": 1, "skill": "Python", "type": "Programming Language"},
            {"id": 2, "skill": "JavaScript", "type": "Programming Language"},
            {"id": 3, "skill": "React", "type": "Framework"},
            {"id": 4, "skill": "Docker", "type": "Tool"},
            {"id": 5, "skill": "SQL", "type": "Database Language"}
        ]

        for skill in skills:
            # Vettore random per test
            vector = np.random.rand(vector_size).tolist()
            points.append(
                PointStruct(
                    id=skill["id"],
                    vector=vector,
                    payload=skill
                )
            )

        client.upsert(collection_name=collection_name, points=points)
        print(f"✅ Inseriti {len(points)} punti nella collezione")

        # Test ricerca
        test_vector = np.random.rand(vector_size).tolist()
        search_result = client.search(
            collection_name=collection_name,
            query_vector=test_vector,
            limit=3
        )

        print(f"\n🔍 Risultati ricerca (top 3):")
        for i, point in enumerate(search_result, 1):
            print(f"  {i}. Score: {point.score:.4f} - {point.payload['skill']}")

        return True

    except Exception as e:
        print(f"❌ Errore: {e}")
        return False

async def test_with_real_embeddings():
    """Test con embeddings reali usando OpenAI e Qdrant in-memory"""
    print("\n🧪 Test con embeddings reali...")

    try:
        from langchain_openai import OpenAIEmbeddings

        # Crea embeddings
        embeddings = OpenAIEmbeddings(
            model=os.getenv('EMBED_MODEL', 'text-embedding-3-small'),
            api_key=os.getenv('OPENAI_API_KEY')
        )

        # Skills di test
        skills = [
            "Python programming",
            "JavaScript development",
            "React framework",
            "Docker containerization",
            "SQL database"
        ]

        # Genera embeddings per ogni skill
        print("  Generazione embeddings...")
        skill_embeddings = []
        for skill in skills:
            embedding = await embeddings.aembed_query(skill)
            skill_embeddings.append(embedding)
            print(f"    ✅ {skill}")

        # Crea Qdrant in-memory con i veri embeddings
        client = QdrantClient(":memory:")
        collection_name = "skills_real"

        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=len(skill_embeddings[0]), distance=Distance.COSINE)
        )

        # Inserisci punti con embeddings reali
        points = []
        for i, (skill, embedding) in enumerate(zip(skills, skill_embeddings)):
            points.append(
                PointStruct(
                    id=i,
                    vector=embedding,
                    payload={"skill": skill}
                )
            )

        client.upsert(collection_name=collection_name, points=points)
        print(f"\n✅ Inseriti {len(points)} punti con embeddings reali")

        # Test ricerca semantica
        query = "Web development with TypeScript"
        print(f"\n🔍 Ricerca semantica per: '{query}'")

        query_embedding = await embeddings.aembed_query(query)
        search_result = client.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=3
        )

        print("  Top 3 risultati più simili:")
        for i, point in enumerate(search_result, 1):
            print(f"    {i}. Score: {point.score:.4f} - {point.payload['skill']}")

        # Test con query italiana
        query_it = "Sviluppo software con Python"
        print(f"\n🔍 Ricerca in italiano: '{query_it}'")

        query_embedding_it = await embeddings.aembed_query(query_it)
        search_result_it = client.search(
            collection_name=collection_name,
            query_vector=query_embedding_it,
            limit=3
        )

        print("  Top 3 risultati più simili:")
        for i, point in enumerate(search_result_it, 1):
            print(f"    {i}. Score: {point.score:.4f} - {point.payload['skill']}")

    except Exception as e:
        print(f"\n❌ Errore: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 60)
    print("TEST QDRANT IN-MEMORY (LOCALE)")
    print("=" * 60)

    # Test base
    if test_qdrant_memory():
        # Test con embeddings reali
        asyncio.run(test_with_real_embeddings())

    print("\n✅ Test completato!")