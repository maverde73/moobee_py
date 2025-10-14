import os
import json
import re
from typing import Dict, Any, Tuple, List, Optional

from dotenv import load_dotenv
from langchain_qdrant import QdrantVectorStore
from pyspark.sql import SparkSession
from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient
from AI.Rag.settings import inject_ingest_settings, qdrant_client_ctx
from AI.Rag.ingestion_rolesubrole import ingest_role_sub_role_extended
from db.context import DBContext
from db.utils import inject_settings

load_dotenv()

# importa la TUA funzione
from AI.Rag.create_Vector_Search_End import get_index_rag

# --- config comune ---
try:
    SCHEMA_MAP: Dict[str, Any] = json.loads(os.getenv("SCHEMA_MAP", "{}"))
except json.JSONDecodeError as e:
    raise RuntimeError("SCHEMA_MAP nel .env non è JSON valido") from e

def _cols(item: str, spec: Dict[str, Any]) -> Tuple[str, str, Optional[List[str]]]:
    cols = spec.get("cols")
    if not cols or len(cols) < 2:
        raise RuntimeError(f"{item}: 'cols' mancante o invalida (atteso ['id_col','text_col'])")
    md = spec.get("metadata")
    meta_cols = [md] if isinstance(md, str) else (list(md) if md else None)
    return cols[0], cols[1], meta_cols

def _table_name(item: str, spec: Dict[str, Any]) -> str:
    return spec.get("table", item)

def _sanitize(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_\-\.]", "_", name)


def ingest_item(
    client,
    embeddings,
    item: str,
    spec: Dict[str, Any],
    export_dir: str,
    batch: int,
    embedding_dimension:int,
    spark,
):
    """
    Ingesta un singolo 'item' (es. skills, roles) dentro Qdrant.
    Legge da Parquet, crea la collection (se non esiste), calcola embeddings e upsert.
    """
   

    id_col, text_col, meta_cols = _cols(item, spec)
    file_name = spec.get("local_file", f"{item}.parquet")
    path = os.path.join(export_dir, file_name)

    if not os.path.exists(path):
        print(f"[WARN] File non trovato: {path} → skip '{item}'")
        return 0

    # 1) Assicura collection su Qdrant
    get_index_rag(
        collection_name=item,
        embedding_dimension=embedding_dimension,
    )

    print(f"\n[LOCAL/Qdrant] item='{item}' → collection='{item}' → file='{file_name}'")

    # 2) Leggi parquet → includi eventuali meta_cols
    select_cols = [id_col, text_col] + (meta_cols or [])
    df = spark.read.parquet(path).select(*select_cols)
    pdf = df.toPandas()  # per dataset grandi, valuta toLocalIterator()

    # 3) VectorStore
    vs = QdrantVectorStore(
        client=client,
        collection_name=item,
        embedding=embeddings,
    )

    # 4) Ingest batch
    texts, metas, ids = [], [], []
    count = 0
    for _, r in pdf.iterrows():
        _id = str(r[id_col])
        _txt = "" if r[text_col] is None else str(r[text_col])

        meta = {id_col: _id, text_col: _txt}
        if meta_cols:
            for mcol in meta_cols:
                # se la colonna manca, metti None
                meta[mcol] = r[mcol] if mcol in r else None

        texts.append(_txt)
        metas.append(meta)
        ids.append(_id)

        if len(texts) >= batch:
            vs.add_texts(texts=texts, metadatas=metas, ids=ids)
            count += len(texts)
            texts, metas, ids = [], [], []

    if texts:
        vs.add_texts(texts=texts, metadatas=metas, ids=ids)
        count += len(texts)

    print(f"[OK] Ingested {count} punti → collection '{item}'")
    return count
# ===================== BACKEND: SPARK LOCAL (QDRANT) =====================

@inject_ingest_settings
def ingest_local_qdrant(url: str, api_key: str | None, export_dir: str, embed_model: str, batch: int):
    spark = SparkSession.builder.appName("QdrantIngestPerItem").getOrCreate()
    client = QdrantClient(url=url, api_key=api_key)
    try:
        embeddings = OpenAIEmbeddings(model=embed_model)

        total = 0
        for item, spec in SCHEMA_MAP.items():
            # ⬇️ passa il client come primo argomento
            total += ingest_item(client, embeddings, item, spec, export_dir, batch, spark)

        print(f"\n[OK] Ingestion completata. Totale punti ingestati: {total}")
    finally:
        # cleanup risorse
        client.close()
        spark.stop()

# ===================== BACKEND: PSG (QDRANT) =====================

from sqlalchemy import Table, MetaData, select, Engine
from sqlalchemy.orm import Session as SASession

@inject_settings
def ingest_item_from_sql_core(
    *,
    engine: Engine,
    schema: str,
    client: QdrantClient,
    embeddings: Any,
    item: str,
    spec: Dict[str, Any],
    batch: int ,
    embedding_dimension: int,
    **kwargs
) -> int:
    id_col, text_col, meta_cols = _cols(item, spec)
    table_name = _table_name(item, spec)
    get_index_rag(collection_name=item, embedding_dimension=embedding_dimension)

    md = MetaData()
    tbl = Table(table_name, md, autoload_with=engine, schema=schema)

    cols = [tbl.c[id_col], tbl.c[text_col]] + ([tbl.c[m] for m in (meta_cols or []) if hasattr(tbl.c, m)])
    stmt = select(*cols)

    vs = QdrantVectorStore(client=client, collection_name=item, embedding=embeddings)

    texts, metas, ids = [], [], []
    count = 0
    with SASession(bind=engine) as ses:
        for row in ses.execute(stmt).yield_per(batch):
            r = row._mapping
            # 👇 adesso id rimane intero
            _id = None if r[id_col] is None else int(r[id_col])
            _txt = "" if r[text_col] is None else str(r[text_col])

            meta = {id_col: _id, text_col: _txt}
            if meta_cols:
                for m in meta_cols:
                    val = r.get(m, None)
                    meta[m] = None if val is None else (str(val) if isinstance(val, (int, float)) else val)

            texts.append(_txt)
            metas.append(meta)
            ids.append(_id)

            if len(texts) >= batch:
                vs.add_texts(texts=texts, metadatas=metas, ids=ids)
                count += len(texts)
                texts, metas, ids = [], [], []

    if texts:
        vs.add_texts(texts=texts, metadatas=metas, ids=ids)
        count += len(texts)

    print(f"[OK][SQL-core] Ingested {count} punti → '{item}' (table {schema}.{table_name})")
    return count

# ========== orchestratore (tutto SCHEMA_MAP dal DB) ==========

@inject_ingest_settings
@inject_settings
def ingest_from_sql_qdrant(
    *,
    url:str,
    api_key:str,
    host:str,
    schema_map: Dict[str, Any],
    batch: int,
    embed_model:str,
    embedding_dimension: int,
    engine: Engine,
    schema: str,
    w_role:float=0.4,
    w_sub:float=0.6,
    **kwargs
) -> int:
    with qdrant_client_ctx(url=url) as client:
  
        embeddings = OpenAIEmbeddings(model=embed_model)
        total = 0
        with DBContext(ensure_schema=True, ensure_tables=False) as db:
            for item, spec in schema_map.items():
                total += ingest_item_from_sql_core(
                    engine=engine,
                    schema=schema,
                    client=client,
                    embeddings=embeddings,
                    item=item,
                    spec=spec,
                    batch=batch,
                    embedding_dimension=embedding_dimension,
                )
            total += ingest_role_sub_role_extended(
            engine=engine,
            client=client,
            embeddings=embeddings,
            embedding_dimension=embedding_dimension,
            batch=batch,
            schema=schema,
            w_role=w_role,
            w_sub=w_sub,
        )
        print(f"\n[OK] Ingestion SQL→Qdrant completata. Totale punti: {total}")
        return total

#-----------ingest only subroles
@inject_ingest_settings
@inject_settings
def ingest_sub_role(
    *,
    url:str,
    api_key:str,
    host:str,
    schema_map: Dict[str, Any],
    batch: int,
    embed_model:str,
    embedding_dimension: int,
    engine: Engine,
    schema: str,
    w_role:float=0.4,
    w_sub:float=0.6,
    **kwargs
) -> int:
    with qdrant_client_ctx(url=url) as client:
  
        embeddings = OpenAIEmbeddings(model=embed_model)
        total = 0
        with DBContext(ensure_schema=True, ensure_tables=False) as db:
            total = ingest_role_sub_role_extended(
                        engine=engine,
                        client=client,
                        embeddings=embeddings,
                        embedding_dimension=embedding_dimension,
                        batch=batch,
                        schema=schema,
                        w_role=w_role,
                        w_sub=w_sub,
                    )
    print(f"\n[OK] Ingestion SQL→Qdrant completata. Totale punti: {total}")
    return total

