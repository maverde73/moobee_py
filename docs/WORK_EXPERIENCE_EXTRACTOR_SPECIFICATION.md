# Work Experience Extractor - Specifica Tecnica
**Data**: 30 Settembre 2025, 18:35
**Versione**: 1.0
**Autore**: Specifica per nuova classe di estrazione esperienze lavorative

---

## 📋 INDICE

1. [Obiettivo](#obiettivo)
2. [Architettura Progetto Esistente](#architettura-progetto-esistente)
3. [Struttura Dati Output](#struttura-dati-output)
4. [Architettura Classe WorkExperienceExtractor](#architettura-classe)
5. [Modelli Pydantic](#modelli-pydantic)
6. [Prompt Engineering](#prompt-engineering)
7. [Pipeline di Estrazione](#pipeline-di-estrazione)
8. [Integrazione con Sistema Esistente](#integrazione)
9. [File da Creare/Modificare](#file-da-creare)
10. [Testing](#testing)

---

## 🎯 OBIETTIVO

Creare una **classe Python** che estrae **tutte le esperienze lavorative** da un CV e le struttura in formato JSON dettagliato, seguendo gli stessi standard architetturali del sistema esistente (CVSkillsPipeline).

### Informazioni da Estrarre

Per ogni esperienza lavorativa:

1. **Informazioni Base**:
   - Cliente/Datore di lavoro (nome azienda)
   - Data inizio (formato ISO: YYYY-MM-DD o YYYY-MM)
   - Data fine (formato ISO o "presente")
   - Durata totale (calcolata in mesi)
   - Località (città, paese)

2. **Ruolo e Responsabilità**:
   - Titolo della posizione/ruolo
   - Livello di seniority (junior/middle/senior/lead)
   - Tipo di contratto (dipendente/freelance/consulente)
   - Responsabilità principali (lista)
   - Risultati ottenuti (KPI, achievements)

3. **Progetto/Attività**:
   - Nome progetto (se specificato)
   - Descrizione dettagliata progetto
   - Settore/Industria del progetto
   - Dimensione team (numero persone)
   - Ruolo nel team (sviluppatore/team lead/architect/etc)

4. **Competenze Tecniche**:
   - Skills utilizzate (lista)
   - Strumenti/Tecnologie usate (lista)
   - Linguaggi di programmazione
   - Framework e librerie
   - Metodologie (Agile, Scrum, etc)

5. **Contesto Aggiuntivo**:
   - Motivazione cambio lavoro (se presente)
   - Note particolari
   - Certificazioni ottenute durante il periodo
   - Formazione ricevuta

---

## 🏗️ ARCHITETTURA PROGETTO ESISTENTE

### Struttura Directory Attuale

```
BE_py/
├── AI/
│   ├── cv_skills_extractor/
│   │   ├── __init__.py
│   │   ├── cv_pipelines.py          # CVSkillsPipeline, ExtractRoleSeniority
│   │   ├── skills_extractor.py       # SkillsExtractor (async, chunk-aware)
│   │   ├── pydantic_models.py        # ExtractionData, SkillExtractor, etc
│   │   └── prompts.py                # Prompt templates
│   ├── core/
│   │   ├── AI_core_chat.py           # AsyncSimpleChain
│   │   ├── AI_batchclass.py          # BatchTaskLocal
│   │   └── AI_vector_query.py        # VectorQueryChain
│   └── llm_factory.py                # make_chat()
├── db/
│   └── skills_roles/
│       ├── matching.py               # match_skills_id, match_role
│       └── reader.py                 # get_role_by_subrole_id
└── api/
    └── routers/
        └── cv_analysis.py            # FastAPI endpoints
```

### Pattern Architetturali Utilizzati

1. **Pydantic per Validazione**:
   - Ogni entità estratta è un `BaseModel`
   - Validatori personalizzati con `@field_validator`
   - Enum per valori fissi

2. **Async/Await**:
   - Tutte le operazioni sono asincrone
   - Uso di `asyncio` per parallelizzazione
   - Pipeline composte da chain async

3. **LangChain Integration**:
   - `AsyncSimpleChain` per chiamate LLM
   - `PydanticOutputParser` per parsing strutturato
   - Prompt templates con variabili

4. **Chunking per Testi Lunghi**:
   - CV diviso in chunks semantici
   - Elaborazione parallela chunks
   - Aggregazione risultati finali

5. **Vector Search (Opzionale)**:
   - HYDE + Qdrant per matching skills
   - Enrich con descrizioni estese

---

## 📊 STRUTTURA DATI OUTPUT

### Formato JSON Output

```json
{
  "experiences": [
    {
      "id": "exp_001",
      "company": {
        "name": "Nexa Data SRL",
        "location": "Roma, Italia",
        "industry": "IT Consulting",
        "size": "50-200 employees"
      },
      "position": {
        "title": "Front End Developer / Team Leader",
        "level": "senior",
        "type": "dipendente"
      },
      "period": {
        "start_date": "2022-12",
        "end_date": "2023-04",
        "is_current": false,
        "duration_months": 5
      },
      "project": {
        "name": "Stellantis Autonomous Driving Portal",
        "description": "Sviluppo interfaccia grafica portale guida automatica",
        "industry": "Automotive",
        "client": "Stellantis",
        "team_size": 4,
        "role_in_team": "Team Leader + Frontend Developer"
      },
      "responsibilities": [
        "Sviluppo parte grafica portale con Angular 15",
        "Integrazione librerie geolocalizzazione (Mapbox, HERE)",
        "Coordinamento 2 risorse junior frontend"
      ],
      "achievements": [
        "Completamento progetto nei tempi previsti",
        "Gestione team junior con successo"
      ],
      "skills": {
        "technologies": ["Angular 15", "Mapbox", "HERE Maps"],
        "languages": ["TypeScript", "JavaScript", "HTML", "CSS"],
        "tools": ["Git", "npm", "VS Code"],
        "methodologies": ["Agile", "Scrum"]
      },
      "extracted_skills_raw": [
        "Angular", "Mapbox", "HERE", "Team Leadership", "Frontend Development"
      ],
      "context": {
        "reason_for_leaving": null,
        "notes": "Primo ruolo con responsabilità di team leadership",
        "certifications_obtained": [],
        "training_received": []
      }
    }
  ],
  "summary": {
    "total_experiences": 8,
    "total_duration_months": 120,
    "total_duration_years": 10.0,
    "career_progression": [
      {"year": 2015, "role": "Stagista", "level": "junior"},
      {"year": 2018, "role": "JavaScript Engineer", "level": "middle"},
      {"year": 2022, "role": "Front End Developer", "level": "senior"},
      {"year": 2023, "role": "Team Leader", "level": "senior"}
    ],
    "companies_worked_for": 5,
    "industries_covered": ["IT Consulting", "Finance", "Automotive"],
    "most_used_skills": [
      {"skill": "Angular", "occurrences": 5},
      {"skill": "React", "occurrences": 3},
      {"skill": "TypeScript", "occurrences": 6}
    ]
  },
  "metadata": {
    "extraction_timestamp": "2025-09-30T18:35:00Z",
    "model_used": "gpt-4o-mini",
    "confidence_score": 0.92,
    "processing_time_ms": 3450
  }
}
```

---

## 🏛️ ARCHITETTURA CLASSE

### Class: `WorkExperienceExtractor`

#### Responsabilità

1. **Estrazione Esperienze**: Estrarre tutte le esperienze lavorative dal CV
2. **Parsing Temporale**: Interpretare date in vari formati (MM/YYYY, YYYY-MM, "presente", etc)
3. **Inferenza Informazioni**: Dedurre informazioni non esplicite (seniority, industria, etc)
4. **Normalizzazione**: Standardizzare nomi aziende, ruoli, skills
5. **Enrichment**: Arricchire con contesto e inferenze

#### Componenti Interni

```
WorkExperienceExtractor
├── _extractor: AsyncSimpleChain             # LLM per estrazione base
├── _enricher: AsyncSimpleChain              # LLM per enrichment
├── _temporal_parser: TemporalParser         # Parse date flessibile
├── _skill_matcher: SkillMatcher             # Match skills con DB
└── _summarizer: ExperienceSummarizer        # Genera summary
```

#### Metodi Principali

1. **`extract(cv_text: str) -> WorkExperienceData`**
   - Entry point principale
   - Coordina tutte le sub-operazioni
   - Ritorna oggetto Pydantic completo

2. **`_extract_raw_experiences(cv_text: str) -> List[RawExperience]`**
   - Estrazione base con LLM
   - Usa PydanticOutputParser
   - Chunk-aware per CV lunghi

3. **`_enrich_experience(raw_exp: RawExperience) -> EnrichedExperience`**
   - Arricchisce singola esperienza
   - Inferisce informazioni mancanti
   - Normalizza valori

4. **`_parse_temporal_info(date_str: str) -> TemporalInfo`**
   - Parse flessibile date
   - Gestisce formati multipli
   - Calcola durate

5. **`_match_skills(exp: EnrichedExperience) -> SkillMatches`**
   - Match skills con database esistente
   - Usa stesso meccanismo di CVSkillsPipeline
   - Ritorna ID skills trovate

6. **`_generate_summary(experiences: List[EnrichedExperience]) -> ExperienceSummary`**
   - Analizza progressione carriera
   - Calcola statistiche aggregate
   - Identifica pattern

---

## 📐 MODELLI PYDANTIC

### Modelli da Creare in `work_experience_models.py`

#### 1. Company Information

```python
class CompanyInfo(BaseModel):
    """Informazioni azienda"""
    name: str = Field(..., description="Nome azienda")
    location: Optional[str] = Field(None, description="Città, Paese")
    industry: Optional[str] = Field(None, description="Settore industria")
    size: Optional[str] = Field(None, description="Dimensione azienda")
```

#### 2. Position Information

```python
class SeniorityLevel(str, Enum):
    INTERN = "intern"
    JUNIOR = "junior"
    MIDDLE = "middle"
    SENIOR = "senior"
    LEAD = "lead"
    DIRECTOR = "director"
    C_LEVEL = "c_level"

class ContractType(str, Enum):
    EMPLOYEE = "dipendente"
    FREELANCE = "freelance"
    CONSULTANT = "consulente"
    CONTRACTOR = "contractor"
    INTERN = "stagista"

class PositionInfo(BaseModel):
    """Informazioni posizione lavorativa"""
    title: str = Field(..., description="Titolo posizione")
    level: SeniorityLevel = Field(..., description="Livello seniority")
    type: ContractType = Field(..., description="Tipo contratto")
```

#### 3. Temporal Information

```python
class TemporalInfo(BaseModel):
    """Informazioni temporali"""
    start_date: str = Field(..., description="Data inizio (ISO format)")
    end_date: Optional[str] = Field(None, description="Data fine o 'presente'")
    is_current: bool = Field(False, description="Esperienza attuale")
    duration_months: Optional[int] = Field(None, description="Durata in mesi")

    @field_validator("duration_months")
    @classmethod
    def calculate_duration(cls, v, info):
        # Calcola automaticamente se non fornito
        pass
```

#### 4. Project Information

```python
class ProjectInfo(BaseModel):
    """Informazioni progetto"""
    name: Optional[str] = Field(None, description="Nome progetto")
    description: str = Field(..., description="Descrizione progetto")
    industry: Optional[str] = Field(None, description="Settore progetto")
    client: Optional[str] = Field(None, description="Cliente finale")
    team_size: Optional[int] = Field(None, description="Dimensione team")
    role_in_team: Optional[str] = Field(None, description="Ruolo nel team")
```

#### 5. Skills Information

```python
class TechnicalSkills(BaseModel):
    """Skills tecniche utilizzate"""
    technologies: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    methodologies: List[str] = Field(default_factory=list)
```

#### 6. Work Experience (Completo)

```python
class WorkExperience(BaseModel):
    """Singola esperienza lavorativa completa"""
    id: str = Field(..., description="ID univoco esperienza")
    company: CompanyInfo
    position: PositionInfo
    period: TemporalInfo
    project: Optional[ProjectInfo] = None
    responsibilities: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    skills: TechnicalSkills
    extracted_skills_raw: List[str] = Field(default_factory=list)
    context: Dict[str, Any] = Field(default_factory=dict)
```

#### 7. Summary Information

```python
class CareerProgression(BaseModel):
    """Step progressione carriera"""
    year: int
    role: str
    level: SeniorityLevel

class SkillFrequency(BaseModel):
    """Frequenza uso skill"""
    skill: str
    occurrences: int

class ExperienceSummary(BaseModel):
    """Summary aggregate esperienze"""
    total_experiences: int
    total_duration_months: int
    total_duration_years: float
    career_progression: List[CareerProgression]
    companies_worked_for: int
    industries_covered: List[str]
    most_used_skills: List[SkillFrequency]
```

#### 8. Output Completo

```python
class WorkExperienceData(BaseModel):
    """Output completo estrazione esperienze"""
    experiences: List[WorkExperience]
    summary: ExperienceSummary
    metadata: Dict[str, Any]
```

---

## 🎨 PROMPT ENGINEERING

### Prompt Template per Estrazione Base

```python
EXPERIENCE_EXTRACTION_PROMPT = """
You are an expert CV analyzer specialized in extracting work experience information.

Given the following CV section, extract ALL work experiences with maximum detail.

CV TEXT:
{cv_text}

For EACH work experience, extract:
1. Company name and location
2. Position title and level
3. Start and end dates (use ISO format YYYY-MM or YYYY-MM-DD)
4. Project name and description
5. Responsibilities (as list)
6. Technologies, tools, and skills used
7. Team size and role
8. Any achievements or results

IMPORTANT RULES:
- Extract EVERY work experience, even if information is incomplete
- If a date is "current" or "presente", mark is_current as true
- Infer seniority level from title and responsibilities
- List ALL technologies mentioned, even in project descriptions
- Include internships and short-term contracts
- Preserve original company names (don't translate)

Output format: {format_instructions}
"""
```

### Prompt Template per Enrichment

```python
EXPERIENCE_ENRICHMENT_PROMPT = """
You are enriching a work experience entry with additional context and inferences.

ORIGINAL EXPERIENCE:
{experience_json}

Tasks:
1. Infer company industry if not specified
2. Estimate company size if not mentioned
3. Infer seniority level from:
   - Position title
   - Responsibilities
   - Years of experience at that point
4. Identify project industry/sector
5. Categorize skills into: technologies, languages, tools, methodologies
6. Add context notes if something is notable

Output the enriched experience in the same JSON format.
"""
```

### Prompt Template per Summary

```python
EXPERIENCE_SUMMARY_PROMPT = """
Analyze the following work experiences and generate a career summary.

EXPERIENCES:
{experiences_json}

Generate:
1. Career progression timeline (role evolution over years)
2. List of all companies worked for
3. Industries/sectors covered
4. Top 10 most frequently used skills
5. Average duration per job
6. Career patterns (e.g., increasing seniority, industry focus, etc.)

Output format: {format_instructions}
"""
```

---

## 🔄 PIPELINE DI ESTRAZIONE

### Flusso Operativo

```
┌─────────────────────────────────────────────────────────────────┐
│                   CV TEXT INPUT (8000+ chars)                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  1. TEXT PREPROCESSING  │
              │  - Split sections       │
              │  - Identify experience  │
              │  - Clean formatting     │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  2. CHUNKING STRATEGY   │
              │  - Group by experience  │
              │  - Max 2000 chars/chunk │
              └────────┬───────────────┘
                       │
                       ▼
         ┌─────────────┴─────────────┐
         │                           │
         ▼                           ▼
┌─────────────────┐         ┌─────────────────┐
│  3A. EXTRACT    │         │  3B. EXTRACT    │
│  EXPERIENCES    │   ...   │  EXPERIENCES    │
│  (Chunk 1)      │         │  (Chunk N)      │
│  [PARALLEL]     │         │  [PARALLEL]     │
└────────┬────────┘         └────────┬────────┘
         │                           │
         └─────────────┬─────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  4. MERGE & DEDUPE     │
              │  - Combine results     │
              │  - Remove duplicates   │
              │  - Sort by date        │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  5. ENRICH EACH EXP    │
              │  - Parse dates         │
              │  - Infer missing info  │
              │  - Normalize values    │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  6. MATCH SKILLS       │
              │  - Query database      │
              │  - Link skill IDs      │
              │  - Add metadata        │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  7. GENERATE SUMMARY   │
              │  - Career progression  │
              │  - Statistics          │
              │  - Top skills          │
              └────────┬───────────────┘
                       │
                       ▼
         ┌─────────────────────────────┐
         │  WorkExperienceData OUTPUT   │
         │  - experiences: [...]        │
         │  - summary: {...}            │
         │  - metadata: {...}           │
         └──────────────────────────────┘
```

### Parallelizzazione

1. **Estrazione chunks**: Parallela con `asyncio.gather()`
2. **Enrichment esperienze**: Parallelo su ogni esperienza
3. **Skill matching**: Batch query al database
4. **Summary generation**: Sequenziale (dipende da risultati precedenti)

---

## 🔗 INTEGRAZIONE CON SISTEMA ESISTENTE

### 1. Aggiunta alla Pipeline Principale

Modificare `ai/cv_skills_extractor/cv_pipelines.py`:

```python
@dataclass
class AnalysisCV:
    """
    Orchestratore dei tre pipeline:
      - ExtractRoleSeniority.run(cv_text)      -> dict
      - CVSkillsPipeline.run(cv_text)          -> dict
      - WorkExperienceExtractor.run(cv_text)   -> dict  # NUOVO
    """
    llm_role: Any
    llm_extract: Any
    llm_desc: Any
    llm_vector: Any
    llm_enricher: Any  # NUOVO: per enrichment esperienze
    vs_endpoint_name: str
    vs_index_fullname: str

    _role_pipe: Optional[ExtractRoleSeniority] = None
    _skills_pipe: Optional[CVSkillsPipeline] = None
    _experience_pipe: Optional[WorkExperienceExtractor] = None  # NUOVO
```

### 2. Nuovo Router API

Aggiungere in `api/routers/work_experience.py`:

```python
@router.post("/cv/extract-experiences")
async def extract_work_experiences(request: CVAnalysisRequest):
    """
    Estrae tutte le esperienze lavorative da un CV

    Returns:
        WorkExperienceData con experiences, summary, metadata
    """
    pass
```

### 3. Integrazione con CV Analysis Completa

Estendere `api/routers/cv_analysis.py`:

```python
@router.post("/cv/analyze-full")
async def analyze_cv_complete(request: CVAnalysisRequest):
    """
    Analisi completa CV:
    - Skills extraction
    - Role/seniority detection
    - Work experiences extraction  # NUOVO

    Returns JSON combinato con tutte le informazioni
    """
    pass
```

### 4. Database Schema Extension

Creare nuove tabelle se necessario:

```sql
-- Tabella esperienze lavorative
CREATE TABLE employee_work_experiences (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id),
    company_name VARCHAR(255),
    position_title VARCHAR(255),
    start_date DATE,
    end_date DATE,
    is_current BOOLEAN DEFAULT FALSE,
    project_description TEXT,
    responsibilities TEXT[], -- Array PostgreSQL
    achievements TEXT[],
    extracted_skills TEXT[],
    matched_skill_ids INTEGER[],
    raw_data JSONB, -- Dati completi JSON
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indici per performance
CREATE INDEX idx_emp_experiences ON employee_work_experiences(employee_id);
CREATE INDEX idx_exp_dates ON employee_work_experiences(start_date, end_date);
CREATE INDEX idx_exp_company ON employee_work_experiences(company_name);
```

---

## 📁 FILE DA CREARE/MODIFICARE

### Nuovi File da Creare

1. **`AI/cv_skills_extractor/work_experience_extractor.py`**
   - Classe principale `WorkExperienceExtractor`
   - Logica estrazione e coordinamento

2. **`AI/cv_skills_extractor/work_experience_models.py`**
   - Tutti i modelli Pydantic
   - Validators e normalizers

3. **`AI/cv_skills_extractor/work_experience_prompts.py`**
   - Template prompts per LLM
   - Varianti per lingue diverse

4. **`AI/cv_skills_extractor/temporal_parser.py`**
   - Classe `TemporalParser`
   - Parse date flessibile
   - Calcolo durate

5. **`AI/cv_skills_extractor/experience_summarizer.py`**
   - Classe `ExperienceSummarizer`
   - Analisi progressione carriera
   - Statistiche aggregate

6. **`api/routers/work_experience.py`**
   - Endpoint FastAPI
   - Request/Response models
   - Integration con extractor

7. **`tests/test_work_experience_extractor.py`**
   - Unit tests
   - Integration tests
   - Test con CV reali

### File da Modificare

1. **`AI/cv_skills_extractor/cv_pipelines.py`**
   - Aggiungere `WorkExperienceExtractor` a `AnalysisCV`
   - Estendere metodo `run()` con opzione "experiences"

2. **`api/routers/cv_analysis.py`**
   - Aggiungere endpoint `/cv/analyze-full`
   - Integrare estrazione esperienze

3. **`api/main.py`**
   - Includere nuovo router work_experience
   - Aggiornare documentazione API

4. **`db/models.py`** (se esiste)
   - Aggiungere modelli per tabella employee_work_experiences

---

## 🧪 TESTING

### Test Strategy

#### 1. Unit Tests

```python
# Test singoli componenti
class TestTemporalParser:
    def test_parse_iso_date()
    def test_parse_month_year()
    def test_parse_current()
    def test_calculate_duration()

class TestWorkExperienceExtractor:
    def test_extract_single_experience()
    def test_extract_multiple_experiences()
    def test_handle_incomplete_data()
    def test_deduplicate_experiences()
```

#### 2. Integration Tests

```python
# Test pipeline completa
async def test_full_extraction_pipeline():
    cv_text = load_test_cv("fabio_valentini.txt")
    extractor = WorkExperienceExtractor(...)
    result = await extractor.extract(cv_text)

    assert len(result.experiences) > 0
    assert result.summary.total_experiences == len(result.experiences)
    assert all(exp.company.name for exp in result.experiences)
```

#### 3. Real CV Tests

```python
# Test con CV reali dalla cartella cv_samples
async def test_with_real_cvs():
    cv_files = ["CV Fabio Valentini.pdf", "CV Andrea Lomonaco.pdf", ...]
    for cv_file in cv_files:
        cv_text = extract_text_from_pdf(cv_file)
        result = await extractor.extract(cv_text)
        validate_result(result)
        save_result_for_review(cv_file, result)
```

### Test Data

Creare CV di test con vari scenari:
- CV con 2-3 esperienze
- CV con 10+ esperienze
- CV con date incomplete
- CV con freelance e dipendente misti
- CV con progetti multipli per azienda
- CV in italiano e inglese

### Success Metrics

1. **Accuracy**: 95%+ delle esperienze estratte correttamente
2. **Completeness**: 90%+ dei campi riempiti
3. **Performance**: < 10 secondi per CV tipico (5 esperienze)
4. **Robustness**: Gestire 100% dei CV senza errori fatali

---

## 🎯 PRIORITÀ IMPLEMENTAZIONE

### Fase 1: Core Functionality (Week 1)
1. Creare modelli Pydantic base
2. Implementare estrazione base (senza enrichment)
3. Parser temporale
4. Test con 3-4 CV semplici

### Fase 2: Enrichment (Week 2)
1. Implementare enrichment con LLM
2. Skill matching con database esistente
3. Normalizzazione valori
4. Test con CV complessi

### Fase 3: Summary & Integration (Week 3)
1. Generatore summary
2. Integrazione con AnalysisCV
3. API endpoints
4. Database schema

### Fase 4: Polish & Production (Week 4)
1. Ottimizzazione performance
2. Error handling robusto
3. Logging e monitoring
4. Documentazione completa
5. Deploy su Railway

---

## 📚 RIFERIMENTI

### Documentazione Interna
- `BE_py/docs/PYTHON_BACKEND_DOCUMENTATION.md` - Architettura generale
- `BE_py/AI/cv_skills_extractor/cv_pipelines.py` - Pipeline esistente
- `BE_py/AI/cv_skills_extractor/pydantic_models.py` - Modelli di riferimento

### Standard da Seguire
- Pydantic v2 syntax (BaseModel, Field, field_validator)
- Async/await per tutte le operazioni I/O
- Type hints completi
- Docstrings dettagliati
- Logging con livelli appropriati

### Dipendenze Necessarie
```python
# requirements_work_experience.txt
pydantic>=2.0.0
langchain-core>=0.1.0
python-dateutil>=2.8.0  # Per parsing date flessibile
```

---

## 🚀 ESEMPIO OUTPUT ATTESO

### Input
```
CV text di Fabio Valentini (8103 caratteri)
```

### Output
```json
{
  "experiences": [
    {
      "id": "exp_001",
      "company": {
        "name": "Nexa Data SRL",
        "location": "Roma, Italia",
        "industry": "IT Consulting",
        "size": null
      },
      "position": {
        "title": "Front End Developer / Team Leader",
        "level": "senior",
        "type": "dipendente"
      },
      "period": {
        "start_date": "2022-12",
        "end_date": "2023-04",
        "is_current": false,
        "duration_months": 5
      },
      "project": {
        "name": "Stellantis Autonomous Driving",
        "description": "Sviluppo parte grafica portale guida automatica...",
        "industry": "Automotive",
        "client": "Stellantis",
        "team_size": 4,
        "role_in_team": "Team Leader + Developer"
      },
      "responsibilities": [
        "Sviluppo con Angular 15",
        "Integrazione Mapbox e HERE",
        "Coordinamento 2 junior developers"
      ],
      "achievements": [],
      "skills": {
        "technologies": ["Angular 15", "Mapbox", "HERE"],
        "languages": ["TypeScript", "JavaScript"],
        "tools": ["Git", "npm"],
        "methodologies": []
      },
      "extracted_skills_raw": ["Angular", "Mapbox", "HERE", "Team Leadership"],
      "context": {
        "reason_for_leaving": null,
        "notes": "Prima esperienza con responsabilità team",
        "certifications_obtained": [],
        "training_received": []
      }
    }
    // ... altre 7 esperienze
  ],
  "summary": {
    "total_experiences": 8,
    "total_duration_months": 120,
    "total_duration_years": 10.0,
    "career_progression": [
      {"year": 2015, "role": "Stagista", "level": "junior"},
      {"year": 2018, "role": "JavaScript Engineer", "level": "middle"},
      {"year": 2022, "role": "Front End Developer", "level": "senior"}
    ],
    "companies_worked_for": 5,
    "industries_covered": ["IT Consulting", "Finance", "Automotive"],
    "most_used_skills": [
      {"skill": "Angular", "occurrences": 5},
      {"skill": "React", "occurrences": 3}
    ]
  },
  "metadata": {
    "extraction_timestamp": "2025-09-30T18:35:00Z",
    "model_used": "gpt-4o-mini",
    "confidence_score": 0.92,
    "processing_time_ms": 3450
  }
}
```

---

## ✅ CHECKLIST COMPLETAMENTO

### Specifica Tecnica
- [x] Obiettivo chiaro definito
- [x] Architettura esistente analizzata
- [x] Struttura dati output specificata
- [x] Modelli Pydantic dettagliati
- [x] Prompt templates definiti
- [x] Pipeline di estrazione descritta
- [x] Integrazione con sistema esistente
- [x] File da creare/modificare elencati
- [x] Test strategy definita
- [x] Priorità implementazione stabilite

### Prossimi Passi
- [ ] Review specifica con team
- [ ] Approvazione architettura
- [ ] Start implementazione Fase 1
- [ ] Setup ambiente di test
- [ ] Preparazione CV di test

---

**Fine Documento**
*Versione 1.0 - 30 Settembre 2025, 18:35*
*Pronto per review e implementazione*