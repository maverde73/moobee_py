from sqlalchemy import select, Table, MetaData
from sqlalchemy.orm import Session as SASession, aliased
from sqlalchemy.sql import outerjoin
import numpy as np
from qdrant_client.http.models import PointStruct, VectorParams, Distance
from qdrant_client.http.exceptions import UnexpectedResponse
from db.utils import inject_settings
from AI.Rag.create_Vector_Search_End import get_index_rag

@inject_settings
def ingest_role_sub_role(
    *,
    engine,
    client,
    collection_name: str = "role_sub_role_vs",
    embeddings,                      # es. OpenAIEmbeddings(...)
    embedding_dimension: int = 1536,
    batch: int = 256,
    schema: str = "public",
    w_role: float = 0.6,
    w_sub: float  = 0.4,
    role_cols: tuple[str, str] = ("Role", "NameKnown_Role"),
    sub_cols:  tuple[str, str] = ("Sub_Role", "NameKnown_Sub_Role"),
):
    # Assicura collection
    get_index_rag(collection_name=collection_name, embedding_dimension=embedding_dimension)

    md = MetaData()
    tbl_roles     = Table("roles", md, autoload_with=engine, schema=schema)
    tbl_sub_roles = Table("sub_roles", md, autoload_with=engine, schema=schema)
    tbl_link      = Table("role_sub_role", md, autoload_with=engine, schema=schema)

    role_raw, role_known = role_cols
    sub_raw,  sub_known  = sub_cols

    # OUTER JOIN su sub_roles per includere link senza sub-role
    j = outerjoin(
        tbl_link.join(tbl_roles, tbl_link.c.id_role == tbl_roles.c.id),
        tbl_sub_roles,
        tbl_link.c.id_sub_role == tbl_sub_roles.c.id
    )

    stmt = select(
        tbl_link.c.id.label("link_id"),
        tbl_roles.c.id.label("role_id"),
        tbl_sub_roles.c.id.label("sub_role_id"),
        getattr(tbl_roles.c, role_raw),
        getattr(tbl_roles.c, role_known),
        getattr(tbl_sub_roles.c, sub_raw, None),
        getattr(tbl_sub_roles.c, sub_known, None),
    ).select_from(j)

    def _first_non_empty(*vals):
        for v in vals:
            if v is None:
                continue
            s = str(v).strip()
            if s:
                return s
        return ""

    def _l2_normalize(vec: np.ndarray) -> np.ndarray:
        n = float(np.linalg.norm(vec))
        return vec if n == 0.0 else vec / n

    def _embed(texts: list[str]) -> list[list[float]]:
        return embeddings.embed_documents(texts)

    total = 0
    ids_buf, role_texts, sub_texts, sub_valid, payloads = [], [], [], [], []

    def _flush():
        nonlocal total, ids_buf, role_texts, sub_texts, sub_valid, payloads
        if not ids_buf:
            return

        r_vecs = _embed(role_texts)
        # Per i sub mancanti facciamo comunque una chiamata di embedding solo per mantenere allineamento,
        # ma poi azzeriamo il contributo con il flag sub_valid.
        s_vecs = _embed([t if v else " " for t, v in zip(sub_texts, sub_valid)])

        pts = []
        for pid, rv, sv, v_sub, pl in zip(ids_buf, r_vecs, s_vecs, sub_valid, payloads):
            rv_np = np.asarray(rv, dtype=np.float32)
            sv_np = np.asarray(sv, dtype=np.float32)
            if rv_np.shape[0] != embedding_dimension or sv_np.shape[0] != embedding_dimension:
                raise ValueError(f"Embedding dim mismatch (atteso {embedding_dimension}).")

            w_sub_eff = (w_sub if v_sub else 0.0)
            comb = _l2_normalize(w_role * rv_np + w_sub_eff * sv_np).tolist()
            pts.append(PointStruct(id=pid, vector=comb, payload=pl))

        client.upsert(collection_name=collection_name, points=pts)
        total += len(ids_buf)
        ids_buf, role_texts, sub_texts, sub_valid, payloads = [], [], [], [], []

    with SASession(bind=engine) as ses:
        for row in ses.execute(stmt).yield_per(batch):
            m = row._mapping
            link_id    = int(m["link_id"])
            role_id    = int(m["role_id"])
            subrole_id = m["sub_role_id"]  # può essere None

            role_text = _first_non_empty(m.get(role_known), m.get(role_raw))
            sub_text  = _first_non_empty(m.get(sub_known),  m.get(sub_raw))

            # se non c'è nemmeno il role_text, non possiamo embeddare nulla → skip
            if not role_text:
                continue

            # prepara payload, mantenendo SEMPRE le chiavi con None se assenti
            payloads.append({
                "id_role": role_id,
                "id_sub_role": int(subrole_id) if subrole_id is not None else None,
                "role": role_text,
                "sub_role": (sub_text or None),
            })

            ids_buf.append(link_id)
            role_texts.append(role_text)
            sub_texts.append(sub_text or " ")      # placeholder sicuro per embedder
            sub_valid.append(bool(sub_text))       # True se esiste sub_text

            if len(ids_buf) >= batch:
                _flush()

        _flush()

    print(f"[OK] Ingested {total} coppie (role, sub_role?) → '{collection_name}'")
    return total



from typing import Optional
import numpy as np
from sqlalchemy import Table, MetaData, select, outerjoin
from sqlalchemy.orm import Session as SASession

# Assumo esistano: get_index_rag, PointStruct, inject_settings
# e che 'client' sia un QdrantClient compatibile con upsert(points=[PointStruct(...)])

@inject_settings
def ingest_role_sub_role_extended(
    *,
    engine,
    client,
    collection_name: str = "role_sub_role_vs",
    embeddings,                      # es. OpenAIEmbeddings(...)
    embedding_dimension: int = 1536,
    batch: int = 256,
    schema: str = "public",
    w_role: float = 0.6,
    w_sub: float  = 0.4,
):
    # 1) Assicura la collection in Qdrant
    get_index_rag(collection_name=collection_name, embedding_dimension=embedding_dimension)

    # 2) Tabelle: link + extended descriptions (PK = FK a roles/sub_roles)
    md = MetaData()
    tbl_link     = Table("role_sub_role", md, autoload_with=engine, schema=schema)
    tbl_role_ext = Table("extended_descriptions_roles", md, autoload_with=engine, schema=schema)
    tbl_sub_ext  = Table("extended_descriptions_sub_roles", md, autoload_with=engine, schema=schema)

    # 3) Join: inner su role_ext (il role deve esistere), outer su sub_ext (può mancare)
    #    link(id_role) -> role_ext(id)
    #    link(id_sub_role) -> sub_ext(id) [LEFT OUTER]
    j = outerjoin(
        tbl_link.join(tbl_role_ext, tbl_link.c.id_role == tbl_role_ext.c.id),
        tbl_sub_ext,
        tbl_link.c.id_sub_role == tbl_sub_ext.c.id
    )

    # 4) Select: id link, id role/sub, e SOLO extended descriptions
    stmt = select(
        tbl_link.c.id.label("link_id"),
        tbl_link.c.id_role.label("role_id"),
        tbl_link.c.id_sub_role.label("sub_role_id"),
        tbl_role_ext.c.Extended_Description_Role.label("role_text"),
        tbl_sub_ext.c.Extended_Description_Sub_Role.label("sub_text"),
        # opzionale: se vuoi nei payload anche i nomi "ridondanti"
        tbl_role_ext.c.Role.label("role_name"),
        tbl_sub_ext.c.Sub_Role.label("sub_role_name"),
    ).select_from(j)

    def _l2_normalize(vec: np.ndarray) -> np.ndarray:
        n = float(np.linalg.norm(vec))
        return vec if n == 0.0 else vec / n

    def _embed(texts: list[str]) -> list[list[float]]:
        return embeddings.embed_documents(texts)

    total = 0
    ids_buf, role_texts, sub_texts, sub_valid, payloads = [], [], [], [], []

    def _flush():
        nonlocal total, ids_buf, role_texts, sub_texts, sub_valid, payloads
        if not ids_buf:
            return

        r_vecs = _embed(role_texts)
        # embed anche per i sub mancanti (placeholder) → poi peso 0 con sub_valid
        s_vecs = _embed([t if v else " " for t, v in zip(sub_texts, sub_valid)])

        pts = []
        for pid, rv, sv, v_sub, pl in zip(ids_buf, r_vecs, s_vecs, sub_valid, payloads):
            rv_np = np.asarray(rv, dtype=np.float32)
            sv_np = np.asarray(sv, dtype=np.float32)

            if rv_np.shape[0] != embedding_dimension or sv_np.shape[0] != embedding_dimension:
                raise ValueError(f"Embedding dim mismatch (atteso {embedding_dimension}).")

            w_sub_eff = (w_sub if v_sub else 0.0)
            comb = _l2_normalize(w_role * rv_np + w_sub_eff * sv_np).tolist()
            pts.append(PointStruct(id=pid, vector=comb, payload=pl))

        client.upsert(collection_name=collection_name, points=pts)
        total += len(ids_buf)
        ids_buf, role_texts, sub_texts, sub_valid, payloads = [], [], [], [], []

    with SASession(bind=engine) as ses:
        for row in ses.execute(stmt).yield_per(batch):
            m = row._mapping
            link_id    = int(m["link_id"])
            role_id    = int(m["role_id"])
            subrole_id = m["sub_role_id"]  # può essere None

            role_text = (m.get("role_text") or "").strip()
            sub_text  = (m.get("sub_text")  or "").strip()

            # Se manca la descrizione estesa del ROLE, non possiamo embeddare → skip
            if not role_text:
                continue

            payloads.append({
                "id_role": role_id,
                "id_sub_role": int(subrole_id) if subrole_id is not None else None,
                # opzionale: includi anche i nomi "umani"
                "role": m.get("role_name"),
                "sub_role": m.get("sub_role_name"),
                # utile per audit/ricerche
                "role_text_src": role_text,
                "sub_text_src": sub_text if sub_text else None,
            })

            ids_buf.append(link_id)
            role_texts.append(role_text)
            sub_texts.append(sub_text or " ")
            sub_valid.append(bool(sub_text))

            if len(ids_buf) >= batch:
                _flush()

        _flush()

    print(f"[OK] Ingested {total} coppie (role, sub_role?) → '{collection_name}' usando solo extended descriptions")
    return total

