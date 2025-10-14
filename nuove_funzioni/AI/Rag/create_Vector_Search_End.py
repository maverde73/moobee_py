# create_Vector_Search_End.py
from typing import Optional, Literal
import os
from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance
from qdrant_client.http.exceptions import UnexpectedResponse
from dotenv import load_dotenv
from AI.Rag.settings import inject_ingest_settings
load_dotenv()




@inject_ingest_settings
def get_index_rag(
    collection_name: str,
    url:str,
    api_key:str,
    distance :str,
    embedding_dimension: int = 1536,
    **kwargs

):
    
    
    dist = getattr(Distance, distance, Distance.COSINE)

    client = QdrantClient(url=url,port=443)
    print("Connessione con qdrantclient eseguita per la creazione della vector collection.")
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size= embedding_dimension, distance=dist),
            timeout=15,
        )
        print(f"[Qdrant] Creata collection '{collection_name}' (dim={ embedding_dimension}, dist={distance})")
        return client, collection_name
    except UnexpectedResponse as e:
        if "already exists" in str(e).lower():
            print(f"[Qdrant] Collection '{collection_name}' già esistente")
        else:
            raise
    finally:
        client.close()


   