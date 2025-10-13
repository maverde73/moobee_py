from __future__ import annotations
from functools import lru_cache, wraps
from typing import Any, Dict, Optional,Callable
from pydantic_settings import BaseSettings



class IngestSettings(BaseSettings):
    
    QDRANT_HOST: str ="qdrant-production-31f8.up.railway.app"
    QDRANT_PORT: str = "6333"
    QDRANT_API_KEY: Optional[str] 
    QDRANT_DISTANCE: str = "COSINE"
    EMBEDDING_DIM: int = 1536

    # Ingest
    SCHEMA_MAP: Dict[str, Any]= {
    "extended_descriptions_roles": {
        "table": "extended_descriptions_roles",
        "cols": ["id", "Extended_Description_Role"],   # id + text
        "metadata": ["Role"],                          # aggiunto nei metadati
    },
    "extended_descriptions_sub_roles": {
        "table": "extended_descriptions_sub_roles",
        "cols": ["id", "Extended_Description_Sub_Role"],   # id + text
        "metadata": ["Sub_Role"],                          # aggiunto nei metadati
    },

    "extended_descriptions_skills": {
        "table": "extended_descriptions_skills",
        "cols": ["id", "Extended_Description"],        # id + text
        "metadata": ["Skill"],                         # aggiunto nei metadati
    },
}
    EMBED_MODEL: str = "text-embedding-3-small"
    BATCH: int = 256
    
    @property
    def QDRANT_URL(self) -> str:
        return f"https://{self.QDRANT_HOST}" 
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"

@lru_cache(maxsize=1)
def get_ingest_settings() -> IngestSettings:
    return IngestSettings()


def inject_ingest_settings(func: Callable):
    @wraps(func)
    def wrapper(*args,
                url: str | None = None,
                api_key: str | None = None,
                host: str | None = None,
                schema_map: Dict[str, Any]|None=None,
                embed_model: str | None = None,
                embedding_dimension:int|None = None,
                batch: int | None = None,
                distance:str|None = None,
                **kwargs):
        s: IngestSettings = get_ingest_settings()
        if url is None:
            url = s.QDRANT_URL
        if api_key is None:
            api_key = s.QDRANT_API_KEY
        if host is None:
            host=s.QDRANT_HOST
        if schema_map is None:
            schema_map=s.SCHEMA_MAP
        if embed_model is None:
            embed_model = s.EMBED_MODEL
        if batch is None:
            batch = s.BATCH
        if embedding_dimension is None:
            embedding_dimension=s.EMBEDDING_DIM
        if distance is None:
            distance = s.QDRANT_DISTANCE
        return func(*args,
                    url=url,
                    api_key=api_key,
                    host=host,
                    schema_map=schema_map,
                    embed_model=embed_model,
                    embedding_dimension=embedding_dimension,
                    batch=batch,
                    distance=distance,
                    **kwargs)
    return wrapper


from contextlib import contextmanager
from typing import Optional
from qdrant_client import QdrantClient

@contextmanager
def qdrant_client_ctx(url: Optional[str]=None, api_key: Optional[str] = None, host:Optional[str]=None,client: Optional[QdrantClient] = None):
    """
    Se `client` è passato, lo riusa e NON lo chiude.
    Se non è passato, crea un client e lo chiude automaticamente all'uscita.
    """
    if client is not None:
        # client gestito dal chiamante
        yield client
    else:
        # Assicura che Railway usi HTTPS
        if url and 'railway.app' in url and not url.startswith('https://'):
            url = f"https://{url}" if not url.startswith('http') else url

        _c = QdrantClient(
            url=url,
            port=443,
            timeout=30,  # Aumenta timeout a 30 secondi
            prefer_grpc=False  # Disabilita gRPC per Railway
        )
        print("Connessione con qdrant client contextmanager")
        print("QDRANT_URL =", url)
        try:
            yield _c
        finally:
            _c.close()