import re
import unicodedata
import pandas as pd
from pandas import DataFrame
from typing import Any, Callable, List, Optional, Tuple, Dict

# Scegli tu quale import usare:
# from db.readers import load_master_roles_df_sqlmodel as default_loader
  # <- ad es. questo
from db.skills_roles.reader import load_master_skills_df_pandas_id,load_master_roles_df_pandas_id
 

def _normalize_str(s: Optional[str]) -> str:
    """Normalizzazione semplice: lowercase, trim, rimozione accenti, compattazione spazi."""
    if s is None:
        return ""
    # to str
    s = str(s)
    # unicode fold (accents → base letters)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    # lowercase
    s = s.lower().strip()
    # rimpiazzo separatori/punteggiatura comuni con spazio
    s = re.sub(r"[^\w\s]+", " ", s, flags=re.UNICODE)
    # compattazione spazi
    s = re.sub(r"\s+", " ", s)
    return s

# ===================== Indice termini (ora con id) =====================

def build_terms_index(
    subrole: bool,
    loader: Callable[..., pd.DataFrame] = load_master_roles_df_pandas_id
) -> pd.DataFrame:
    """
    Costruisce indice termini_normalizzati → (canonical_id, canonical_name).
    Output: DataFrame con colonne: [term_norm, canonical_id, canonical_name]
    """
    master = loader(subrole=subrole)
    if master.empty:
        return pd.DataFrame(columns=["term_norm", "canonical_id", "canonical_name"])

    key = "Sub_Role" if subrole else "Role"
    known = f"NameKnown_{key}"
    syns = f"Synonyms_{key}"

    # 1) Canonical
    part1 = master[["id", key]].copy()
    part1["term_norm"] = part1[key].map(_normalize_str)
    part1["canonical_id"] = part1["id"]
    part1["canonical_name"] = part1[key]

    # 2) Known name
    part2 = master[["id", known, key]].copy()
    part2["term_norm"] = part2[known].map(_normalize_str)
    part2["canonical_id"] = part2["id"]
    part2["canonical_name"] = part2[key]

    # 3) Synonyms (explode)
    part3 = master[["id", syns, key]].copy()
    part3[syns] = part3[syns].apply(lambda x: x if isinstance(x, list) else ([] if x is None else [x]))
    part3 = part3.explode(syns, ignore_index=True)
    part3["term_norm"] = part3[syns].map(_normalize_str)
    part3["canonical_id"] = part3["id"]
    part3["canonical_name"] = part3[key]

    idx = pd.concat(
        [
            part1[["term_norm", "canonical_id", "canonical_name"]],
            part2[["term_norm", "canonical_id", "canonical_name"]],
            part3[["term_norm", "canonical_id", "canonical_name"]],
        ],
        ignore_index=True,
    )

    # pulizia
    idx = idx[idx["term_norm"] != ""]
    # dedup: se stesso termine punta allo stesso id, tieni una sola riga
    idx = idx.drop_duplicates(subset=["term_norm", "canonical_id"])

    return idx.reset_index(drop=True)

# ===================== Match singolo (ritorna id + name) =====================
def match_role(
    role: str,
    subrole: bool = False,
    loader: Callable[..., pd.DataFrame] = load_master_roles_df_pandas_id,
    allow_ambiguous: bool = False,
) -> Optional[Dict[str, Any]]:
    """
    Ritorna:
      - dict {"id": int, "name": str} se match unico
      - None se nessun match
      - se più candidati: ValueError (default) o primo candidato se allow_ambiguous=True
    """
    idx = build_terms_index(subrole=subrole, loader=loader)
    if idx.empty:
        return None

    term = _normalize_str(role)
    rows = idx.loc[idx["term_norm"] == term, ["canonical_id", "canonical_name"]].dropna().drop_duplicates()
    cands = rows.to_dict(orient="records")

    if len(cands) == 0:
        return None
    if len(cands) > 1 and not allow_ambiguous:
        raise ValueError(f"Ambiguità per '{role}' → candidati: {cands}")

    chosen = cands[0]
    return {"matched_id": int(chosen["canonical_id"]), "matched_role": str(chosen["canonical_name"])}


# ===================== Match batch (mapping + df di debug) =====================

def match_roles_batch(
    roles: List[str],
    subrole: bool = False,
    loader: Callable[..., pd.DataFrame] = load_master_roles_df_pandas_id,
    allow_ambiguous: bool = False,
) -> Tuple[Dict[str, Optional[Dict[str, Any]]], pd.DataFrame]:
    """
    Ritorna:
      - mapping input -> {"id": int, "name": str} oppure None
      - DataFrame di debug con colonne: [input, input_norm, canonical_id, canonical_name, status]
        status ∈ {"matched", "none", "ambiguous"}
    """
    idx = build_terms_index(subrole=subrole, loader=loader)

    results: Dict[str, Optional[Dict[str, Any]]] = {}
    rows = []

    for r in roles:
        term = _normalize_str(r)
        sub = idx.loc[idx["term_norm"] == term, ["canonical_id", "canonical_name"]].dropna().drop_duplicates()
        cands = sub.to_dict(orient="records")

        if len(cands) == 0:
            results[r] = None
            rows.append({"input": r, "input_norm": term, "canonical_id": None, "canonical_name": None, "status": "none"})
        elif len(cands) == 1 or allow_ambiguous:
            chosen = cands[0]
            results[r] = {"id": int(chosen["canonical_id"]), "name": str(chosen["canonical_name"])}
            rows.append({
                "input": r,
                "input_norm": term,
                "canonical_id": int(chosen["canonical_id"]),
                "canonical_name": str(chosen["canonical_name"]),
                "status": "matched" if len(cands) == 1 else "ambiguous-picked"
            })
        else:
            # ambiguità non consentita
            results[r] = None
            # salvo tutti i candidati in righe multiple per trasparenza
            for c in cands:
                rows.append({
                    "input": r,
                    "input_norm": term,
                    "canonical_id": int(c["canonical_id"]),
                    "canonical_name": str(c["canonical_name"]),
                    "status": "ambiguous"
                })

    return results, pd.DataFrame(rows)







def build_input_df_pandas(skills: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    skills = [{"skill_name": "Python", "skill_synonyms": ["Py", "Python Lang"]}, ...]
    - skill_name: None rimane None
    - skill_synonyms: None -> [] ; elementi None -> "" (stringa vuota)
    """
    normalized = []
    for d in skills:
        name = d.get("skill_name")
        syns = d.get("skill_synonyms") or []
        syns = ["" if s is None else str(s) for s in syns]
        normalized.append({"skill_name": None if name is None else str(name),
                           "skill_synonyms": syns})
    return pd.DataFrame(normalized, columns=["skill_name", "skill_synonyms"])



def match_skills_id(
    skills: List[Dict[str, Any]],
    loader: Callable[..., pd.DataFrame] = load_master_skills_df_pandas_id,
) -> List[Dict[str, Any]]:
    """
    Ritorna una lista di dict:
      [
        {"skill_name": <input name>, "matched_skill": <canonical str | None>, "matched_id": <int | None>},
        ...
      ]
    - matched_* = None se nessun match (su nome o sinonimi).
    """
    print(f"    🔍 match_skills_id chiamata con {len(skills)} skills")

    # 0) Master (Skill, NameKnown_Skill, Synonyms_Skill[list], id) dal DB
    print(f"    📊 Caricamento skills dal database...")
    master = loader()
    print(f"    ✅ Database skills caricate: {len(master)} righe")
    if master.empty or not skills:
        # Nessun master o nessun input → lista con soli None per i match
        return [{"skill_name": s.get("skill_name"),
                 "matched_skill": None,
                 "matched_id": None} for s in skills]

    # 1) Costruisci indice termini → skill_canonical + id
    part1 = master[["id", "Skill"]].copy()
    part1["term_norm"] = part1["Skill"].map(_normalize_str)
    part1["skill_canonical"] = master["Skill"]

    part2 = master[["id", "NameKnown_Skill", "Skill"]].copy()
    part2["term_norm"] = part2["NameKnown_Skill"].map(_normalize_str)
    part2["skill_canonical"] = part2["Skill"]

    part3 = master[["id", "Synonyms_Skill", "Skill"]].copy()
    part3["Synonyms_Skill"] = part3["Synonyms_Skill"].apply(
        lambda x: x if isinstance(x, list) else ([] if x is None else [x])
    )
    part3 = part3.explode("Synonyms_Skill", ignore_index=True)
    part3["term_norm"] = part3["Synonyms_Skill"].map(_normalize_str)
    part3["skill_canonical"] = part3["Skill"]

    master_terms = pd.concat(
        [
            part1[["id", "term_norm", "skill_canonical"]],
            part2[["id", "term_norm", "skill_canonical"]],
            part3[["id", "term_norm", "skill_canonical"]],
        ],
        ignore_index=True,
    )
    master_terms = master_terms[master_terms["term_norm"] != ""].drop_duplicates()

    # 2) Prepara input (nome + sinonimi → termini normalizzati)
    input_df = build_input_df_pandas(skills)
    if input_df.empty:
        return []

    input_df["skill_name_norm"] = input_df["skill_name"].map(_normalize_str)
    tmp = input_df.explode("skill_synonyms", ignore_index=True)
    tmp["syn_norm"] = tmp["skill_synonyms"].map(_normalize_str)

    # unpivot (nome_norm + syn_norm) → term_norm
    input_flat = pd.DataFrame({
        "skill_name": pd.concat([tmp["skill_name"], tmp["skill_name"]], ignore_index=True),
        "term_norm":  pd.concat([tmp["skill_name_norm"], tmp["syn_norm"]], ignore_index=True),
    })
    input_flat = input_flat[input_flat["term_norm"] != ""].drop_duplicates()

    # 3) Join sui termini
    joined = input_flat.merge(master_terms, on="term_norm", how="left")

    # 4) Aggregazione a livello di skill_name (primo match non nullo)
    def _first_not_null(s: pd.Series):
        for v in s:
            if pd.notna(v):
                return v
        return None

    agg = (
        joined.groupby("skill_name", dropna=False)
              .agg(
                  matched_skill=("skill_canonical", _first_not_null),
                  matched_id=("id", _first_not_null),
              )
              .reset_index()
    )

    # 5) Riporta anche gli input senza nessuna riga joinata
    full = input_df[["skill_name"]].drop_duplicates().merge(agg, on="skill_name", how="left")

    # 6) Costruisci l’unica lista richiesta
    out: List[Dict[str, Any]] = []
    for _, r in full.iterrows():
        out.append({
            "skill_name": r["skill_name"],
            "matched_skill": r["matched_skill"] if pd.notna(r.get("matched_skill")) else None,
            "matched_id": int(r["matched_id"]) if pd.notna(r.get("matched_id")) else None,
        })

    return out


def match_skills_id_extended(
    skills: List[Dict[str, Any]],
    loader: Callable[..., pd.DataFrame] = load_master_skills_df_pandas_id,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], pd.DataFrame]:
    """
    Ritorna (present, missing, matches_df)
    - present: lista dei dict input che hanno almeno un match (nome o sinonimi)
    - missing: lista dei dict input senza match
    - matches_df: DataFrame con dettagli del match (skill_name, term_norm, skill_canonical, id)
    """

    # 0) Master (Skill, NameKnown_Skill, Synonyms_Skill[list], id) dal DB
    master = loader()
    if master.empty:
        return (
            [],
            [{"skill_name": r.get("skill_name"), "skill_synonyms": r.get("skill_synonyms", [])} for r in skills],
            pd.DataFrame(columns=["skill_name", "term_norm", "skill_canonical", "id"]),
        )

    # 1) Costruisci indice termini → skill_canonical + id
    # canonical
    part1 = master[["id", "Skill"]].copy()
    part1["term_norm"] = part1["Skill"].map(_normalize_str)
    part1["skill_canonical"] = master["Skill"]

    # known name
    part2 = master[["id", "NameKnown_Skill", "Skill"]].copy()
    part2["term_norm"] = part2["NameKnown_Skill"].map(_normalize_str)
    part2["skill_canonical"] = part2["Skill"]

    # synonyms (explode)
    part3 = master[["id", "Synonyms_Skill", "Skill"]].copy()
    part3["Synonyms_Skill"] = part3["Synonyms_Skill"].apply(
        lambda x: x if isinstance(x, list) else ([] if x is None else [x])
    )
    part3 = part3.explode("Synonyms_Skill", ignore_index=True)
    part3["term_norm"] = part3["Synonyms_Skill"].map(_normalize_str)
    part3["skill_canonical"] = part3["Skill"]

    master_terms = pd.concat(
        [
            part1[["id", "term_norm", "skill_canonical"]],
            part2[["id", "term_norm", "skill_canonical"]],
            part3[["id", "term_norm", "skill_canonical"]],
        ],
        ignore_index=True,
    )
    # rimuovi termini vuoti e dedup
    master_terms = master_terms[master_terms["term_norm"] != ""].drop_duplicates()

    # 2) Prepara input (nome + sinonimi → termini normalizzati)
    input_df = build_input_df_pandas(skills)
    if input_df.empty:
        return [], [], pd.DataFrame(columns=["skill_name", "term_norm", "skill_canonical", "id"])

    input_df["skill_name_norm"] = input_df["skill_name"].map(_normalize_str)
    # explode synonyms
    tmp = input_df.explode("skill_synonyms", ignore_index=True)
    tmp["syn_norm"] = tmp["skill_synonyms"].map(_normalize_str)

    # unpivot (nome_norm + syn_norm) → term_norm
    input_flat = pd.DataFrame({
        "skill_name": pd.concat([tmp["skill_name"], tmp["skill_name"]], ignore_index=True),
        "term_norm": pd.concat([tmp["skill_name_norm"], tmp["syn_norm"]], ignore_index=True),
    })
    input_flat = input_flat[input_flat["term_norm"] != ""].drop_duplicates()

    # 3) Join sui termini
    joined = input_flat.merge(master_terms, on="term_norm", how="left")

    # matches_df: solo righe con match
    matches_df = joined[joined["skill_canonical"].notna()][
        ["skill_name", "term_norm", "skill_canonical", "id"]
    ].copy()

    # 4) Aggregazione a livello di skill_name
    def _first_not_null(s: pd.Series):
        for v in s:
            if pd.notna(v):
                return v
        return None

    agg = (
        joined.groupby("skill_name", dropna=False)
              .agg(
                  matched_skill=("skill_canonical", _first_not_null),
                  matched_id=("id", _first_not_null),
                  matched_terms=("term_norm", lambda s: list(pd.unique(s.dropna()))),
              )
              .reset_index()
    )

    # 5) Riporta anche gli input senza nessuna riga joinata
    input_only = input_df[["skill_name", "skill_synonyms"]].copy()
    full = input_only.merge(agg, on="skill_name", how="left")
    full["matched_terms"] = full["matched_terms"].apply(lambda x: x if isinstance(x, list) else [])
    full["present"] = full["matched_skill"].notna()

    # 6) Proietta present/missing
    present, missing = [], []
    for _, r in full.iterrows():
        item = {
            "skill_name": r["skill_name"],
            "skill_synonyms": r["skill_synonyms"] or [],
            "present": bool(r["present"]),
            "matched_skill": r["matched_skill"],
            "matched_id": r["matched_id"],
            "matched_terms": r["matched_terms"],
        }
        (present if item["present"] else missing).append(item)

    return present, missing, matches_df


'''
#-----------------------OLD----------------------------------------------------------------
def build_terms_index(subrole: bool,
                      loader: Callable[..., pd.DataFrame] = load_master_roles_df) -> pd.DataFrame:
    """
    Costruisce una tabella termini normalizzati →
    ruolo canonico (Role/Sub_Role). Deduplica i termini.
    Output: DataFrame con colonne: [term_norm, canonical]
    """
    master = loader(subrole=subrole)  # colonne: Role/NameKnown_Role/Synonyms_Role o Sub_*
    if master.empty:
        return pd.DataFrame(columns=["term_norm", "canonical"])

    key = "Sub_Role" if subrole else "Role"
    known = f"NameKnown_{key}"
    syns = f"Synonyms_{key}"

    # Assicura colonne presenti
    for col in (key, known, syns):
        if col not in master.columns:
            raise RuntimeError(f"Colonna mancante nel master: {col}. Presenti: {list(master.columns)}")

    # Normalizza i 3 insiemi di termini
    # 1) Canonical (nome principale)
    part1 = master[[key]].copy()
    part1["term_norm"] = part1[key].map(_normalize_str)
    part1["canonical"] = master[key]

    # 2) Known name
    part2 = master[[known, key]].copy()
    part2["term_norm"] = part2[known].map(_normalize_str)
    part2["canonical"] = master[key]

    # 3) Synonyms (explode su lista)
    part3 = master[[syns, key]].copy()
    # garantisci che sia lista
    part3[syns] = part3[syns].apply(lambda x: x if isinstance(x, list) else ([] if x is None else [x]))
    part3 = part3.explode(syns)
    part3["term_norm"] = part3[syns].map(_normalize_str)
    part3["canonical"] = part3[key]

    # Concat e pulizia
    idx = pd.concat(
        [part1[["term_norm", "canonical"]],
         part2[["term_norm", "canonical"]],
         part3[["term_norm", "canonical"]]],
        ignore_index=True,
    )
    # togli termini vuoti
    idx = idx[idx["term_norm"] != ""]
    # deduplica per (term_norm, canonical)
    idx = idx.drop_duplicates(subset=["term_norm", "canonical"])

    return idx

def match_role(role: str,
               subrole: bool = False,
               loader: Callable[..., pd.DataFrame] =load_master_roles_df) -> Optional[str]:
    """
    Replica la tua logica:
    - ritorna il ruolo canonico (string) se match unico
    - ritorna None se nessun match
    - solleva ValueError se trovati più ruoli canonici per lo stesso termine
    """
    idx = build_terms_index(subrole=subrole, loader=loader)
    if idx.empty:
        return None

    term = _normalize_str(role)
    cand = idx.loc[idx["term_norm"] == term, "canonical"].dropna().unique().tolist()

    if len(cand) == 0:
        return None
    #if len(cand) > 1:
        #raise ValueError(f"Trovati più ruoli canonici per lo stesso termine '{role}': {cand}")
    return cand[0]

def match_roles_batch(roles: List[str],
                      subrole: bool = False,
                      loader: Callable[..., pd.DataFrame] =load_master_roles_df
                      ) -> Tuple[Dict[str, Optional[str]], pd.DataFrame]:
    """
    Versione batch: ritorna
      - mapping input->canonical (o None)
      - dataframe dei match (input_term_norm, canonical) per debug/report
    """
    idx = build_terms_index(subrole=subrole, loader=loader)
    idx = idx.drop_duplicates(subset=["term_norm", "canonical"])

    results: Dict[str, Optional[str]] = {}
    rows = []
    for r in roles:
        term = _normalize_str(r)
        cands = idx.loc[idx["term_norm"] == term, "canonical"].dropna().unique().tolist()
        if len(cands) == 0:
            results[r] = None
        elif len(cands) == 1:
            results[r] = cands[0]
            rows.append({"input": r, "input_norm": term, "canonical": cands[0]})
        else:
            print(f"input: r, input_norm: term, canonical: AMBIGUO: {cands}")
            # in batch non solleviamo; scegli tu se preferisci fallire
            # qui segnalo None e accumulo i candidati per ispezione
            results[r] = None
            rows.append({"input": r, "input_norm": term, "canonical":  cands[0]})
    return results, pd.DataFrame(rows)


    
# ---------------------- MATCHING LOGIC (Pandas) ---------------------------
def match_skills(
    skills: List[Dict[str, Any]],
    loader: Callable[..., pd.DataFrame] = load_master_skills_df,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], DataFrame]:
    """
    Ritorna (present, missing, matches_df)
    - present: lista dei dict input che hanno almeno un match (nome o sinonimi)
    - missing: lista dei dict input senza match
    - matches_df: DataFrame con dettagli del match (skill_name, term_norm, skill_canonical)
    """

    # 0) Master (Skill, NameKnown_Skill, Synonyms_Skill[list]) dal DB
    master = loader()
    if master.empty:
        return [], [{"skill_name": r.get("skill_name"), "skill_synonyms": r.get("skill_synonyms", [])} for r in skills], pd.DataFrame(columns=["skill_name","term_norm","skill_canonical"])

    # 1) Costruisci indice termini → skill_canonical
    # canonical
    part1 = master[["Skill"]].copy()
    part1["term_norm"] = part1["Skill"].map(_normalize_str)
    part1["skill_canonical"] = master["Skill"]

    # known name
    part2 = master[["NameKnown_Skill", "Skill"]].copy()
    part2["term_norm"] = part2["NameKnown_Skill"].map(_normalize_str)
    part2["skill_canonical"] = part2["Skill"]

    # synonyms (explode)
    part3 = master[["Synonyms_Skill", "Skill"]].copy()
    part3["Synonyms_Skill"] = part3["Synonyms_Skill"].apply(
        lambda x: x if isinstance(x, list) else ([] if x is None else [x])
    )
    part3 = part3.explode("Synonyms_Skill", ignore_index=True)
    part3["term_norm"] = part3["Synonyms_Skill"].map(_normalize_str)
    part3["skill_canonical"] = part3["Skill"]

    master_terms = pd.concat(
        [part1[["term_norm", "skill_canonical"]],
         part2[["term_norm", "skill_canonical"]],
         part3[["term_norm", "skill_canonical"]]],
        ignore_index=True
    )
    # rimuovi termini vuoti e dedup
    master_terms = master_terms[master_terms["term_norm"] != ""].drop_duplicates()

    # 2) Prepara input (nome + sinonimi → termini normalizzati)
    input_df = build_input_df_pandas(skills)
    if input_df.empty:
        return [], [], pd.DataFrame(columns=["skill_name","term_norm","skill_canonical"])

    input_df["skill_name_norm"] = input_df["skill_name"].map(_normalize_str)
    # explode synonyms
    tmp = input_df.explode("skill_synonyms", ignore_index=True)
    tmp["syn_norm"] = tmp["skill_synonyms"].map(_normalize_str)

    # unpivot (nome_norm + syn_norm) → term_norm
    input_flat = pd.DataFrame({
        "skill_name": pd.concat([tmp["skill_name"], tmp["skill_name"]], ignore_index=True),
        "term_norm":  pd.concat([tmp["skill_name_norm"], tmp["syn_norm"]], ignore_index=True),
    })
    input_flat = input_flat[input_flat["term_norm"] != ""].drop_duplicates()

    # 3) Join sui termini
    joined = input_flat.merge(master_terms, on="term_norm", how="left")

    # matches_df: solo righe con match
    matches_df = joined[joined["skill_canonical"].notna()][["skill_name", "term_norm", "skill_canonical"]].copy()

    # 4) Aggregazione a livello di skill_name
    def _first_not_null(s: pd.Series):
        for v in s:
            if pd.notna(v):
                return v
        return None

    agg = (
        joined.groupby("skill_name", dropna=False)
              .agg(matched_skill=("skill_canonical", _first_not_null),
                   matched_terms=("term_norm", lambda s: list(pd.unique(s.dropna()))))
              .reset_index()
    )

    # 5) Riporta anche gli input senza nessuna riga joinata (se mai capitasse)
    input_only = input_df[["skill_name", "skill_synonyms"]].copy()
    full = input_only.merge(agg, on="skill_name", how="left")
    full["matched_terms"] = full["matched_terms"].apply(lambda x: x if isinstance(x, list) else [])
    full["present"] = full["matched_skill"].notna()

    # 6) Proietta present/missing
    present, missing = [], []
    for _, r in full.iterrows():
        item = {
            "skill_name": r["skill_name"],
            "skill_synonyms": r["skill_synonyms"] or [],
            "present": bool(r["present"]),
            "matched_skill": r["matched_skill"],
            "matched_terms": r["matched_terms"],
        }
        (present if item["present"] else missing).append(item)

    return present, missing, matches_df

'''