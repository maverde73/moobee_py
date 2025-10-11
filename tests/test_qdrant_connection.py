#!/usr/bin/env python3
"""
Test connessione e funzionalità Qdrant vector store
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

def test_qdrant_connection():
    """Test connessione base a Qdrant"""
    print("🔧 Test connessione Qdrant...")
    print(f"  Host: {os.getenv('QDRANT_HOST')}")
    print(f"  Port: {os.getenv('QDRANT_PORT')}")

    try:
        # Crea client Qdrant
        client = QdrantClient(
            host=os.getenv('QDRANT_HOST'),
            port=int(os.getenv('QDRANT_PORT', 6333)),
            api_key=os.getenv('QDRANT_API_KEY') if os.getenv('QDRANT_API_KEY') != 'None' else None,
            https=True  # Railway usa HTTPS
        )

        print("\n✅ Connessione stabilita!")

        # Lista collezioni
        print("\n📚 Collezioni disponibili:")
        collections = client.get_collections()

        if collections.collections:
            for coll in collections.collections:
                print(f"  - {coll.name}")
                # Info sulla collezione
                coll_info = client.get_collection(coll.name)
                print(f"    • Punti: {coll_info.points_count}")
                print(f"    • Dimensione vettori: {coll_info.config.params.vectors.size if hasattr(coll_info.config.params.vectors, 'size') else 'N/A'}")
        else:
            print("  Nessuna collezione trovata")

        # Test ricerca nella collezione 'skills' se esiste
        if any(c.name == 'skills' for c in collections.collections):
            print("\n🔍 Test ricerca nella collezione 'skills'...")

            # Crea un vettore di test (random per ora)
            test_vector = np.random.rand(1536).tolist()  # Dimensione standard per text-embedding-3-small

            # Cerca i 5 più vicini
            search_result = client.search(
                collection_name="skills",
                query_vector=test_vector,
                limit=5
            )

            print(f"  Trovati {len(search_result)} risultati:")
            for i, point in enumerate(search_result[:3], 1):
                print(f"    {i}. Score: {point.score:.4f}")
                if point.payload:
                    print(f"       Payload: {point.payload}")

        return True

    except Exception as e:
        print(f"\n❌ Errore connessione: {e}")
        return False

async def test_vector_search_with_embedding():
    """Test ricerca con embedding reale usando OpenAI"""
    print("\n🧪 Test ricerca con embedding reale...")

    try:
        from langchain_openai import OpenAIEmbeddings

        # Crea embeddings
        embeddings = OpenAIEmbeddings(
            model=os.getenv('EMBED_MODEL', 'text-embedding-3-small'),
            api_key=os.getenv('OPENAI_API_KEY')
        )

        # Testo di esempio
        test_text = "Python programming language"
        print(f"  Testo di test: '{test_text}'")

        # Genera embedding
        print("  Generazione embedding...")
        embedding = await embeddings.aembed_query(test_text)
        print(f"  ✅ Embedding generato (dimensione: {len(embedding)})")

        # Connetti a Qdrant
        client = QdrantClient(
            host=os.getenv('QDRANT_HOST'),
            port=int(os.getenv('QDRANT_PORT', 6333)),
            api_key=os.getenv('QDRANT_API_KEY') if os.getenv('QDRANT_API_KEY') != 'None' else None,
            https=True
        )

        # Cerca nella collezione skills
        if client.collection_exists("skills"):
            print("\n  🔍 Ricerca nella collezione 'skills'...")
            search_result = client.search(
                collection_name="skills",
                query_vector=embedding,
                limit=5
            )

            print(f"  📊 Top 5 risultati più simili:")
            for i, point in enumerate(search_result, 1):
                print(f"    {i}. Score: {point.score:.4f}")
                if point.payload:
                    # Mostra skill name se presente
                    skill_name = point.payload.get('Skill', point.payload.get('NameKnown_Skill', 'N/A'))
                    print(f"       Skill: {skill_name}")
                    if 'id' in point.payload:
                        print(f"       ID: {point.payload['id']}")
        else:
            print("  ⚠️ Collezione 'skills' non trovata")

    except Exception as e:
        print(f"\n❌ Errore: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 60)
    print("TEST CONNESSIONE E FUNZIONALITÀ QDRANT")
    print("=" * 60)

    # Test connessione base
    if test_qdrant_connection():
        # Test con embedding reale
        asyncio.run(test_vector_search_with_embedding())

    print("\n✅ Test completato!")