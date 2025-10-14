import os
import asyncio
from typing import Any, Dict, List, Union, Optional
from qdrant_client import QdrantClient
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain.schema import Document
from AI.Rag.settings import inject_ingest_settings, qdrant_client_ctx


def _filter_metadata(doc_meta: Dict[str, Any], columns: Optional[List[str]]) -> Dict[str, Any]:
    if not columns:
        return doc_meta
    missing = [k for k in columns if k not in doc_meta]
    if missing:
        raise ValueError(f"chiavi mancanti nei metadati: {','.join(missing)}")
    # Mantieni solo i metadati nelle "columns" indicate (se esistono nel payload)
    return {k: v for k, v in doc_meta.items() if k in columns}


# ---------------------- QDRANT ----------------------
def _resolve_qdrant_id_key(collection: str, explicit: Optional[str] = None, payload_example: Optional[Dict[str, Any]] = None) -> str:
    # 1) esplicito
    if explicit:
        return explicit
    # 2) env per collection
    env_key = os.getenv(f"QDRANT_ID_KEY__{collection}")
    if env_key:
        return env_key
    # 3) env globale
    env_key = os.getenv("QDRANT_ID_KEY")
    if env_key:
        return env_key
    # 4) fallback su chiavi comuni se presenti
    candidates = ["doc_id", "id", "uuid", "skill_name", "primary_key"]
    if payload_example:
        for c in candidates:
            if c in payload_example:
                return c
    # 5) ultima spiaggia
    return "id"



def _qdrant_retriever(collection_name: str, client:QdrantClient,embeddings:OpenAIEmbeddings, k: int, search_type: str = "similarity", search_kwargs: Optional[Dict[str, Any]] = None, **kwargs):
    
    vs = QdrantVectorStore(client=client, collection_name=collection_name, embedding=embeddings)
    return vs.as_retriever(search_type=search_type, search_kwargs=(search_kwargs or {"k": k}))

async def _qdrant_vector_search_retriever(
    collection_name: str,
    url:str, 
    api_key:str,
    embeddings:OpenAIEmbeddings,
    query: str,
    k: int,
    columns: Optional[List[str]] = None,         # <--- accettiamo columns per filtrare metadata in output
    id_key: Optional[str] = None,                # <--- id dinamico
    semaphore: Optional[asyncio.Semaphore] = None,
    **kwargs
) -> Dict[str, Any]:
    
    sem = semaphore or asyncio.Semaphore(1)

    with qdrant_client_ctx(url=url, api_key=api_key) as client:
    
        retriever = _qdrant_retriever(collection_name,client,embeddings, k)
    
        async with sem:
            results = await retriever.ainvoke(query)
            

    # deduci id_key (può dipendere dalla collection)
    sample_meta = (results[0].metadata if results else None)
    resolved_id_key = _resolve_qdrant_id_key(collection_name, explicit=id_key, payload_example=sample_meta or {})

    identifiers: List[Any] = []
    processed_results = []
    for r in results:
        print("retriever_metadata", r.metadata)
        # filtra i metadati secondo 'columns' (opzionale)
        meta = _filter_metadata(r.metadata, columns)
        meta[resolved_id_key]=r.metadata.get(resolved_id_key,None)
        
        identifiers.append(meta)
        # ricrea Document con metadata filtrati (opzionale ma pulito)
        try:
            
            processed_results.append(Document(page_content=r.page_content, metadata=meta))
        except Exception:
            # se LangChain cambia import, teniamo l'oggetto originale
            processed_results.append(r)

    return {"identifiers": identifiers, "complete_results": processed_results}

# ------------------- API PUBBLICA -------------------
@inject_ingest_settings
def vector_search_as_retriever(
    collection_name: str,
    url:str, api_key:str,embeddings:OpenAIEmbeddings,
    k: int,
    **kwargs
):
    """
   
    Qdrant: interpreta 'vs_index_fullname' come 'collection_name';
            'columns' viene usato per filtrare i metadati restituiti;
            'id_key' può essere passato o dedotto dinamicamente.
    """
    
        # per Qdrant ritorniamo direttamente un retriever;
        # i filtri su metadata in output li applichiamo in _qdrant_vector_search_retriever
    client = QdrantClient(url=url,api_key=api_key)
    return _qdrant_retriever(collection_name=collection_name,client=client,embeddings=embeddings ,k=k)

@inject_ingest_settings
async def vector_search_retriever(
    collection_name: str,
    url:str, api_key:str,
    embeddings:OpenAIEmbeddings,
    query: str,
    k: int,
    semaphore: Optional[asyncio.Semaphore] = None,
    columns: Optional[List[str]] = None,  # <--- per Qdrant: post-filter dei metadata
    id_key: Optional[str] = None,  
    **kwargs       # <--- per Qdrant: chiave dinamica per identifiers
) -> Dict[str, Any]:
    """
    
    Qdrant:     (collection_name, '-', query, k, ... columns=..., id_key=...)
    """
    
    
        
    return await _qdrant_vector_search_retriever(
            collection_name=collection_name,
            url=url, 
            api_key=api_key,
            query=query,
            embeddings=embeddings,
            k=k,
            columns=columns,
            id_key=id_key,
            semaphore=semaphore )
