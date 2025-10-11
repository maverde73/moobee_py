#!/usr/bin/env python3
"""
Fix per il timeout di Qdrant su Railway
"""

import os
from dotenv import load_dotenv
load_dotenv()

# SOLUZIONI PER IL TIMEOUT DI QDRANT SU RAILWAY

print("=" * 60)
print("SOLUZIONI PER TIMEOUT QDRANT SU RAILWAY")
print("=" * 60)

print("\n1️⃣ VERIFICA URL E PORTA:")
print(f"   Host attuale: {os.getenv('QDRANT_HOST')}")
print(f"   Porta attuale: {os.getenv('QDRANT_PORT')}")
print("\n   ✅ Assicurati che l'URL sia corretto su Railway")
print("   ✅ Verifica che il servizio sia PUBBLICO (non privato)")

print("\n2️⃣ AGGIUNGI HTTPS NEL CLIENT:")
print("""
   Modifica il client Qdrant per usare HTTPS:

   client = QdrantClient(
       url=f"https://{os.getenv('QDRANT_HOST')}",  # Usa HTTPS
       api_key=os.getenv('QDRANT_API_KEY'),
       timeout=30,  # Aumenta timeout
       prefer_grpc=False  # Disabilita gRPC
   )
""")

print("\n3️⃣ CONFIGURAZIONE .env CORRETTA:")
print("""
   # Esempio configurazione Railway:
   QDRANT_HOST=qdrant-production-31f8.up.railway.app
   QDRANT_PORT=443  # Usa 443 per HTTPS, non 6333
   QDRANT_USE_HTTPS=true
   QDRANT_API_KEY=your_api_key_here
""")

print("\n4️⃣ SOLUZIONE ALTERNATIVA - QDRANT CLOUD:")
print("""
   Invece di Railway, usa Qdrant Cloud (gratuito fino a 1GB):

   1. Vai su https://cloud.qdrant.io
   2. Crea un cluster gratuito
   3. Ottieni l'URL del cluster (es: xyz.europe-west3-0.gcp.cloud.qdrant.io)
   4. Aggiorna .env:
      QDRANT_HOST=xyz.europe-west3-0.gcp.cloud.qdrant.io
      QDRANT_PORT=6333
      QDRANT_API_KEY=your_api_key
""")

print("\n5️⃣ SOLUZIONE LOCALE PER SVILUPPO:")
print("""
   Usa Docker locale per sviluppo:

   docker run -p 6333:6333 qdrant/qdrant

   Poi aggiorna .env:
   QDRANT_HOST=localhost
   QDRANT_PORT=6333
   QDRANT_API_KEY=
""")

print("\n6️⃣ FIX NEL CODICE:")
print("""
   Modifica AI/Rag/settings.py per gestire Railway:
""")

# Mostra il codice fix
fix_code = '''
from qdrant_client import QdrantClient
import os

def get_qdrant_client():
    """Crea client Qdrant con gestione Railway"""
    host = os.getenv('QDRANT_HOST')
    port = int(os.getenv('QDRANT_PORT', 6333))
    api_key = os.getenv('QDRANT_API_KEY')

    # Se Railway, usa HTTPS
    if 'railway.app' in host:
        url = f"https://{host}"
        return QdrantClient(
            url=url,
            api_key=api_key,
            timeout=30,
            prefer_grpc=False
        )
    else:
        # Locale o altro
        return QdrantClient(
            host=host,
            port=port,
            api_key=api_key if api_key != 'None' else None
        )
'''

print(fix_code)

print("\n7️⃣ VERIFICA CONNESSIONE:")
print("   Esegui: python test_qdrant_connection.py")
print("   per verificare se le modifiche funzionano")

print("\n" + "=" * 60)
print("RACCOMANDAZIONE: Usa Qdrant Cloud o Docker locale")
print("Railway può avere problemi di networking con Qdrant")
print("=" * 60)