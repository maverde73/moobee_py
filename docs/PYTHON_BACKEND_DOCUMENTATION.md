# Python Backend (BE_py) - Documentazione Completa
**Data creazione: 29 Settembre 2025, 10:45**

## 📋 Panoramica del Sistema

Il backend Python (`BE_py`) è un sistema avanzato di intelligenza artificiale e machine learning progettato per gestire:
- **Scoring e valutazione competenze** tramite tornei AI
- **Estrazione skill da CV** con elaborazione NLP
- **Gestione ruoli e competenze** con database PostgreSQL
- **Vector search e RAG** (Retrieval-Augmented Generation)
- **Multi-tournament AI** per valutazioni parallele

## 🏗️ Architettura del Sistema

```
BE_py/
├── AI/                          # Core AI e Machine Learning
│   ├── core/                    # Moduli AI principali
│   │   ├── AI_multitournament.py
│   │   ├── AI_batchclass.py
│   │   ├── AI_vector_query.py
│   │   └── AI_core_chat.py
│   ├── cv_skills_extractor/    # Estrazione competenze da CV
│   ├── Rag/                     # Retrieval-Augmented Generation
│   ├── punctuation_model/       # Modello punteggiatura
│   ├── llm_factory.py          # Factory per modelli LLM
│   ├── prompts.py              # Template prompt AI
│   └── pydantic_models.py     # Modelli dati Pydantic
├── db/                         # Database e persistenza
│   ├── models.py               # Modelli SQLModel
│   ├── context.py              # Context manager DB
│   ├── settings.py             # Configurazioni database
│   └── skills_roles/           # Gestione skill-ruoli
├── chains/                     # Configurazioni chain AI
│   └── config_chain.py
├── scoring_jobs.py             # Job di scoring principale
├── utils.py                    # Utilità generali
└── migration.py               # Script migrazioni DB
```

## 🔑 Classi e Moduli Principali

### 1. **scoring_jobs.py** - Entry Point Principale
Il cuore del sistema di scoring che orchestla valutazioni AI parallele.

#### Classi Principali:
```python
@dataclass
class ScoringJobConfig:
    """Configurazione per job di scoring"""
    name: str                    # Nome del job
    fetch: Fetcher               # Funzione recupero dati DB
    build_map: Builder           # Costruttore mappatura
    prompt: str                  # Prompt AI per valutazione
    updater: Updater            # Funzione aggiornamento DB
    out_json: str               # File output JSON
    use_cache: bool = True      # Utilizzo cache
    batch_size: int = 10        # Dimensione batch
    parallel_targets: int = 100 # Target paralleli
```

```python
class SkillRelevanceScorer:
    """Gestore scoring competenze con tornei AI"""
    def __init__(self, cfg: ScoringJobConfig, llm_tournament, sem_async_chain_tournament)
    async def run() -> int  # Esegue scoring e aggiorna DB
```

#### Job Configurati:
1. **skill_roles_value**: Valuta rilevanza skill → ruoli
2. **skill_subroles_value**: Valuta rilevanza skill → sottoruoli
3. **role_skills_grading**: Valuta importanza ruoli → skill
4. **subrole_skills_grading**: Valuta importanza sottoruoli → skill

### 2. **AI/core/AI_multitournament.py** - Sistema Tornei AI
Gestisce tornei AI multipli in parallelo per valutazioni massive.

```python
class MultiTournamentRunner:
    """Lancia tornei paralleli per valutazioni"""
    def __init__(
        tournament_factory: Callable[[], TournamentChain],
        parallel_targets: int = 10,
        keep_full_outputs: bool = False,
        batch_size_policy: Union[int, Dict, Callable]
    )

    async def run_shared(targets: List[str], candidates: List[str])
    async def run_per_target(candidates_by_target: Dict[str, List[str]])
```

### 3. **AI/core/AI_core_chat.py** - Chain AI Base
Gestione conversazioni e chain AI asincrone.

```python
class AsyncSimpleChain:
    """Chain AI asincrona riutilizzabile"""
    def __init__(
        llm: Any,
        prompt_str: str,
        parser: Optional[PydanticOutputParser],
        pydantic_class: Optional[BaseModel],
        semaphore: Optional[asyncio.Semaphore]
    )

    async def __call__(input_dict: Dict[str, Any]) -> Dict[str, Any]
    def render_prompt(input_dict: Dict[str, Any]) -> str
```

```python
class TournamentChain:
    """Chain per tornei di valutazione AI"""
    # Gestisce tornei con strategie:
    # - TOP1_SCORE: Seleziona il migliore
    # - Strategy enum con diverse modalità
    # - Rescaling tra round
    # - Batch processing parallelo
```

### 4. **db/models.py** - Modelli Database
Definisce la struttura dati con SQLModel.

```python
class Roles(SQLModel, table=True):
    """Tabella ruoli principali"""
    id: int = Field(primary_key=True)
    Role: str
    NameKnown_Role: Optional[str]
    Synonyms_Role: Optional[List[str]]

class SubRoles(SQLModel, table=True):
    """Tabella sottoruoli"""
    id: int = Field(primary_key=True)
    Sub_Role: str
    NameKnown_Sub_Role: Optional[str]
    Synonyms_Sub_Role: Optional[List[str]]

class Skills(SQLModel, table=True):
    """Tabella competenze"""
    id: int = Field(primary_key=True)
    Skill: str
    NameKnown_Skill: Optional[str]
    Synonyms_Skill: Optional[List[str]]

class ExtendedTechSkillsRolesDescriptionsFull(SQLModel, table=True):
    """Mappatura skill-ruoli con valutazioni"""
    id_skill: int  # FK a Skills
    id_role: int   # FK a Roles
    Value: Optional[float]    # Score skill→role
    Grading: Optional[float]  # Score role→skill
```

### 5. **db/context.py** - Context Manager Database
Gestione sicura connessioni database.

```python
class DBContext:
    """Context manager per operazioni DB"""
    def __init__(
        ensure_schema: bool = True,
        ensure_tables: bool = False,
        dispose_on_exit: bool = False
    )

    @property
    def engine(self) -> Engine
    @property
    def schema(self) -> str
```

### 6. **AI/cv_skills_extractor/** - Estrazione Skill da CV
Sistema completo per analisi CV e estrazione competenze.

```python
class SkillsExtractor:
    """Estrae skill da testo CV"""
    # Supporta:
    # - Chunk processing
    # - Deduplica skill
    # - Classificazione skill type
    # - Matching con DB master

class CVSkillsPipeline:
    """Pipeline completa estrazione CV"""
    # 1. Estrae skill con Pydantic model
    # 2. Deduplica per skill_name
    # 3. Match contro master table
    # 4. Enrich skill mancanti
    # 5. Vector search per suggerimenti
```

### 7. **AI/llm_factory.py** - Factory LLM
Factory pattern per creazione modelli AI.

```python
def make_chat(model: str, temperature: float = 0.0, **kwargs):
    """Crea istanza ChatOpenAI configurata"""
    return ChatOpenAI(model=model, temperature=temperature, **kwargs)
```

### 8. **chains/config_chain.py** - Configurazioni AI
Configurazioni centralizzate per tutti i modelli AI.

```python
MODELS = {
    "desc":   "gpt-4.1-mini",
    "syn":    "gpt-4.1-mini",
    "class":  "gpt-4.1-mini",
    "tourn":  "gpt-4.1-mini",
}

# LLM configurati
llm_desc = make_chat(MODELS["desc"], temperature=0.4)
llm_tournament = make_chat(MODELS["tourn"], temperature=0.0)

# Semafori per rate limiting
sem_desc = asyncio.Semaphore(150)
sem_async_chain_tournament = asyncio.Semaphore(150)
```

## 🔄 Flussi di Lavoro Principali

### 1. **Scoring Skills-Roles**
```mermaid
graph LR
    A[Fetch Data DB] --> B[Build Mapping]
    B --> C[Multi-Tournament AI]
    C --> D[Score Calculation]
    D --> E[Update DB]
    D --> F[Cache JSON]
```

### 2. **Estrazione CV**
```mermaid
graph LR
    A[CV Text] --> B[Extract Skills]
    B --> C[Deduplicate]
    C --> D[Match Master DB]
    D --> E[Enrich Missing]
    E --> F[Vector Search]
    F --> G[Return Results]
```

## 🗄️ Schema Database

### Tabelle Principali:
- **roles**: Ruoli principali (id, Role, NameKnown_Role, Synonyms_Role)
- **sub_roles**: Sottoruoli (id, Sub_Role, NameKnown_Sub_Role, Synonyms_Sub_Role)
- **skills**: Competenze (id, Skill, NameKnown_Skill, Synonyms_Skill)
- **role_sub_role**: Relazione ruoli-sottoruoli
- **extended_tech_skills_roles_descriptions_full**: Mappatura skill-ruoli con scoring

### Campi Scoring:
- **Value**: Score skill → role (quanto una skill è rilevante per un ruolo)
- **Grading**: Score role → skill (quanto un ruolo richiede una skill)

## 🚀 Esecuzione

### Comando Principale:
```bash
cd BE_py
python scoring_jobs.py
```

### Flusso Esecuzione:
1. Carica configurazioni da `.env`
2. Inizializza connessione PostgreSQL
3. Configura modelli AI (GPT-4.1-mini)
4. Esegue 4 job di scoring in parallelo:
   - skill → roles (Value)
   - skill → subroles (Value)
   - role → skills (Grading)
   - subrole → skills (Grading)
5. Salva risultati in JSON cache
6. Aggiorna database con scoring

## 🔧 Configurazione

### Environment Variables (.env):
```bash
PG_URL=postgresql://user:pass@host:port/db
PG_SCHEMA=public
ECHO_SQL=False
OPENAI_API_KEY=sk-...
```

### Parametri Tuning:
- **batch_size**: 10 (items per batch AI)
- **parallel_targets**: 100 (valutazioni parallele)
- **max_parallel_batches**: 6
- **temperature**: 0.0 (deterministic) - 0.4 (creative)
- **semaphore sizes**: 10-150 (rate limiting)

## 🎯 Use Cases

1. **Valutazione Competenze Dipendenti**
   - Scoring automatico skill tecniche
   - Matching ruoli-competenze
   - Suggerimenti percorsi crescita

2. **Analisi CV**
   - Estrazione automatica competenze
   - Classificazione skill type
   - Matching con requisiti posizione

3. **Ottimizzazione Team**
   - Analisi gap competenze
   - Suggerimenti formazione
   - Team composition optimization

## 📊 Performance e Scalabilità

- **Parallelismo**: Fino a 100 valutazioni simultanee
- **Caching**: JSON cache per evitare ricalcoli
- **Batch Processing**: Ottimizzato per grandi volumi
- **Async/Await**: Massima efficienza I/O
- **Connection Pooling**: Gestione efficiente DB

## 🔒 Sicurezza

- **SQL Injection Protection**: SQLModel/SQLAlchemy ORM
- **Rate Limiting**: Semaphore per API calls
- **Environment Variables**: Credenziali in .env
- **Transaction Management**: Context manager DB
- **Error Handling**: Try/except comprehensivi

## 🔗 Integrazione con BE_nodejs

Il backend Python si integra con Node.js per:
- Fornire scoring AI avanzato
- Processare CV e documenti
- Arricchire dati competenze
- Vector search semantico

## 📝 Note Tecniche

- **Python Version**: 3.8+
- **Async Framework**: asyncio nativo
- **ORM**: SQLModel (Pydantic + SQLAlchemy)
- **AI Models**: OpenAI GPT-4.1-mini
- **Vector DB**: Support per RAG
- **Concurrency**: Semaphore-based rate limiting

---
*Documentazione generata il 29 Settembre 2025, 10:45*