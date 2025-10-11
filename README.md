# BE_py - Python AI/ML Backend

**Data organizzazione**: 30 Settembre 2025, 17:30

Backend Python per servizi AI/ML della piattaforma Moobee.

## 📁 Struttura del Progetto

```
BE_py/
├── api/                    # 🚀 API FastAPI principale (PRODUCTION)
│   ├── main.py            # Entry point FastAPI
│   ├── routers/           # Endpoints REST
│   │   ├── health.py      # Health check
│   │   ├── cv_analysis.py # CV analysis con CVSkillsPipeline
│   │   ├── scoring.py     # Scoring endpoints
│   │   ├── skills.py      # Skills management
│   │   └── rag.py         # RAG endpoints (disabled)
│   └── models/            # Pydantic models
│       ├── requests.py    # Request models
│       └── responses.py   # Response models
│
├── AI/                     # 🤖 Moduli AI/ML
│   ├── cv_skills_extractor/    # CV skills extraction (PRODUCTION)
│   ├── Rag/                    # RAG system
│   ├── core/                   # Core AI utilities
│   └── punctuation_model/      # Punctuation model
│
├── db/                     # 💾 Database utilities
│   ├── context.py         # DB context manager (READONLY)
│   └── skills_roles/      # Skills and roles management
│
├── tests/                  # ✅ Test files
│   ├── test_extraction_*.py
│   ├── test_pipeline_*.py
│   ├── test_qdrant_*.py
│   └── test_vector_search.py
│
├── archive/                # 📦 Old server versions
│   ├── run_server*.py     # Versioni server obsolete
│   └── ...
│
├── scripts/                # 🛠️ Utility scripts
│   ├── migration*.py      # DB migration scripts
│   ├── fix_qdrant_timeout.py
│   ├── scoring_jobs.py
│   └── setup.sh
│
├── docs/                   # 📚 Documentation
│   └── PYTHON_BACKEND_DOCUMENTATION.md
│
├── logs/                   # 📝 Log files
│   └── server_output.log
│
├── chains/                 # ⛓️ LangChain chains
│
├── start_api_server.py     # 🚀 Server starter script (USE THIS)
├── utils.py               # Utilities
├── requirements*.txt      # Dependencies
└── .env                   # Environment variables
```

## 🚀 Quick Start

### 1. Avvia il server API (PRODUCTION)

```bash
cd /home/mgiurelli/sviluppo/moobee/BE_py
source .venv/bin/activate
python start_api_server.py
```

Il server partirà su: `http://0.0.0.0:8001`

### 2. Verifica lo stato

```bash
# Health check (no auth richiesta)
curl http://localhost:8001/api/health

# API docs (Swagger)
open http://localhost:8001/api/docs
```

## 📡 API Endpoints

### Health Check
- **GET** `/api/health` - Status del servizio (no auth)

### CV Analysis
- **POST** `/api/cv/analyze` - Analizza CV con CVSkillsPipeline
  - Estrae skills e competenze
  - Match con DB (1805 skills)
  - Seniority assessment
  - Richiede: `Authorization: Bearer <token>`, `X-Request-ID`, `X-Tenant-ID`

### Scoring
- **POST** `/api/scoring/calculate` - Calcola scoring skills-to-role

### Skills
- **GET** `/api/skills/search` - Ricerca skills nel DB

## 🔒 Autenticazione

Tutti gli endpoint (eccetto `/api/health`) richiedono:

```bash
Authorization: Bearer <NODEJS_API_TOKEN>
X-Request-ID: <unique_request_id>
X-Tenant-ID: <tenant_identifier>
```

Token configurato in `.env`:
```
NODEJS_API_TOKEN=your_secret_token_here
```

## 🗄️ Database

**IMPORTANTE**: BE_py ha accesso **READONLY** al database.
- ✅ Può leggere: skills, roles, competencies
- ❌ NON può scrivere: tutti i salvataggi vanno tramite BE_nodejs

Database: PostgreSQL (Railway)
- 1805 skills
- 68 sub-roles
- 6791 technical skills
- 51 role descriptions

## 🤖 AI Models

- **LLM**: GPT-4o-mini (OpenAI)
- **Temperature**: 0.0-0.4 (depending on task)
- **Vector Store**: Qdrant (Railway)
- **Embedding Model**: text-embedding-3-small

## 📊 CV Analysis Pipeline

1. **Text Extraction**: Extract text from CV
2. **Skill Detection**: AI-based skill extraction (CVSkillsPipeline)
3. **Database Matching**: Match with 1805 skills in DB
4. **Categorization**:
   - **Matched Skills**: Found in DB (with skill_id)
   - **Transversal Skills**: Technical skills not in DB
5. **Seniority Assessment**: AI-based role and seniority detection
6. **Return JSON**: Structured response for BE_nodejs

## 🔧 Configuration

### Environment Variables (.env)
```
# Database
DATABASE_URL=postgresql://...

# OpenAI
OPENAI_API_KEY=sk-...

# Qdrant
QDRANT_URL=https://...
QDRANT_API_KEY=...

# Auth
NODEJS_API_TOKEN=your_secret_token

# CORS
ALLOWED_ORIGINS=http://localhost:3000,https://...
```

### Timeout Settings
- **Keep-Alive**: 600 seconds (10 minuti)
- **Graceful Shutdown**: 30 seconds
- Configurato per CV lunghi e processing complessi

## 📦 Dependencies

**Main**: `requirements.txt`
- fastapi
- uvicorn
- pydantic
- openai
- qdrant-client
- psycopg2-binary
- python-dotenv

**Minimal**: `requirements-minimal.txt` (testing)
**Complete**: `requirements_complete.txt` (all features)
**FastAPI Only**: `requirements_fastapi.txt`

## 🧪 Testing

```bash
# Run all tests
cd tests/
python -m pytest

# Test specific module
python test_extraction_fix.py
python test_qdrant_connection.py
python test_vector_search.py
```

## 📝 Logs

Log file: `logs/server_output.log`

Log format:
```
2025-09-30 17:21:32,172 - module - LEVEL - message
```

## 🗂️ Archive

La cartella `archive/` contiene vecchie versioni del server:
- `run_server.py` - Versione base
- `run_server_with_extractor.py` - Con CV extractor
- `run_server_debug.py` - Debug mode
- ...

**Non usare questi file** - Usare solo `start_api_server.py`

## 🔗 Integration with BE_nodejs

BE_nodejs chiama BE_py per:
1. **CV Analysis**: POST `/api/cv/analyze`
2. **Skills Matching**: Verifica se skills estratte esistono in DB
3. **Scoring**: Calcola match tra skills e ruoli

BE_nodejs è responsabile di:
- Salvare risultati nel database
- Gestire tenant users
- Authentication frontend
- Business logic

## 🐛 Troubleshooting

### Server non parte
```bash
# Controlla porta 8001
lsof -i :8001

# Pulisci cache Python
find . -type d -name "__pycache__" -exec rm -rf {} +
```

### Import errors
```bash
# Verifica Python path
echo $PYTHONPATH

# Reinstalla dependencies
pip install -r requirements.txt
```

### Database connection
```bash
# Test connection
python scripts/test_db_connection.py
```

## 📚 Documentation

- **API Docs**: http://localhost:8001/api/docs (Swagger UI)
- **ReDoc**: http://localhost:8001/api/redoc
- **OpenAPI**: http://localhost:8001/api/openapi.json
- **Python Backend**: docs/PYTHON_BACKEND_DOCUMENTATION.md

## 🎯 Development Workflow

1. Modifica codice in `api/` o `AI/`
2. Test con file in `tests/`
3. Restart server: `python start_api_server.py`
4. Verifica con Swagger: http://localhost:8001/api/docs
5. Test integration con BE_nodejs

## 📧 Support

Per problemi o domande:
- Check logs: `logs/server_output.log`
- Review docs: `docs/PYTHON_BACKEND_DOCUMENTATION.md`
- Test endpoints: http://localhost:8001/api/docs

---

**Status**: ✅ PRODUCTION READY
**Last Update**: 30 Settembre 2025, 17:30
**Python Version**: 3.12
**FastAPI Version**: 0.104+