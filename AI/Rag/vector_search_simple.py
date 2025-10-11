"""
Simplified vector search for Qdrant without decorators
Created: 29 Settembre 2025, 21:39
"""
import os
from typing import Dict, Any, List, Optional
import asyncio
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchAny
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv()

async def simple_vector_search(
    query: str,
    collection_name: str = "skills",
    k: int = 5,
    semaphore: Optional[asyncio.Semaphore] = None,
    columns: Optional[List[str]] = None,
    id_key: str = "id"
) -> Dict[str, Any]:
    """
    Simplified vector search that directly connects to Qdrant
    without using problematic decorators.
    """

    # Get settings directly
    qdrant_host = os.getenv('QDRANT_HOST', 'qdrant-production-31f8.up.railway.app')
    qdrant_api_key = os.getenv('QDRANT_API_KEY')
    openai_api_key = os.getenv('OPENAI_API_KEY')

    # Ensure HTTPS for Railway
    if 'railway.app' in qdrant_host:
        url = f"https://{qdrant_host}"
    else:
        url = f"http://{qdrant_host}"

    try:
        # Initialize embeddings
        embeddings = OpenAIEmbeddings(
            openai_api_key=openai_api_key,
            model="text-embedding-3-small"
        )

        # Get query embedding
        query_vector = await embeddings.aembed_query(query)

        # Initialize Qdrant client
        client = QdrantClient(
            url=url,
            port=443,
            api_key=qdrant_api_key if qdrant_api_key != 'None' else None,
            timeout=30,
            prefer_grpc=False
        )

        # Perform search
        if semaphore:
            async with semaphore:
                search_result = client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=k
                )
        else:
            search_result = client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=k
            )

        # Format results
        results = []
        identifiers = []

        for hit in search_result:
            payload = hit.payload or {}

            # Filter columns if specified
            if columns:
                filtered_payload = {k: v for k, v in payload.items() if k in columns}
            else:
                filtered_payload = payload

            results.append({
                "score": hit.score,
                "payload": filtered_payload
            })

            # Extract identifier
            if id_key in payload:
                identifiers.append(payload[id_key])

        # Close client
        client.close()

        return {
            "identifiers": identifiers,
            "complete_results": results
        }

    except Exception as e:
        print(f"❌ Vector search error: {e}")
        # Return empty results on error
        return {
            "identifiers": [],
            "complete_results": []
        }