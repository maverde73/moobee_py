#!/usr/bin/env python3
"""
Test connessione Qdrant su Railway con HTTPS
"""

import os
from dotenv import load_dotenv
load_dotenv()

from qdrant_client import QdrantClient

print("🔧 Test connessione Qdrant Railway con HTTPS...")
print(f"  Host: {os.getenv('QDRANT_HOST')}")
print(f"  Port: {os.getenv('QDRANT_PORT')}")

try:
    # URL con HTTPS
    url = f"https://{os.getenv('QDRANT_HOST')}"

    print(f"\n  Connessione a: {url}")

    client = QdrantClient(
        url=url,
        port=443,
        api_key=os.getenv('QDRANT_API_KEY') if os.getenv('QDRANT_API_KEY') != 'None' else None,
        timeout=30,
        prefer_grpc=False
    )

    print("  ✅ Client creato, verifico collezioni...")

    # Test veloce
    collections = client.get_collections()
    print(f"  ✅ Connesso! Trovate {len(collections.collections)} collezioni")

    for coll in collections.collections[:3]:
        print(f"     - {coll.name}")

    client.close()
    print("\n✅ Connessione Railway funzionante!")

except Exception as e:
    print(f"\n❌ Errore: {e}")
    print("\n💡 Suggerimenti:")
    print("  1. Verifica che Qdrant su Railway sia pubblico")
    print("  2. Controlla le variabili d'ambiente su Railway")
    print("  3. Prova Qdrant Cloud o Docker locale")