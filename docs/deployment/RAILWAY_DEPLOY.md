# Railway Deployment Guide - BE_py (Python AI Service)

## 📦 Deployment Automatico

Questo servizio Python è configurato per il deployment automatico su Railway.

### File di Configurazione

- **railway.json**: Configurazione build e deploy Railway
- **Procfile**: Comando start per Heroku/Railway compatibility
- **runtime.txt**: Versione Python (3.11)
- **requirements.txt**: Dipendenze Python
- **.railwayignore**: File esclusi dal build

### Setup su Railway

#### 1. Crea Nuovo Servizio

```bash
# Railway CLI (opzionale)
railway link

# O tramite Railway Dashboard:
# 1. New Project → Deploy from GitHub repo
# 2. Seleziona branch: main
# 3. Root Directory: BE_py
```

#### 2. Variabili d'Ambiente Richieste

Configura queste variabili in Railway Dashboard → Variables:

```env
# Database
DATABASE_URL=postgresql://user:password@host:port/database

# OpenAI API
OPENAI_API_KEY=sk-...

# Qdrant Vector Database
QDRANT_URL=https://...
QDRANT_API_KEY=...

# Application
PORT=8001
HOST=0.0.0.0
ENVIRONMENT=production

# Optional: Logging
LOG_LEVEL=info
```

#### 3. Build Settings

Railway auto-detecta Python e usa:
- **Builder**: NIXPACKS
- **Build Command**: `pip install --no-cache-dir -r requirements.txt`
- **Start Command**: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`

#### 4. Deploy

```bash
git add .
git commit -m "feat: Add Railway deployment config for BE_py"
git push origin main
```

Railway rileva automaticamente il push e avvia il deployment.

### Verifica Deployment

1. **Health Check**:
   ```bash
   curl https://your-service.railway.app/health
   ```

2. **API Documentation**:
   ```
   https://your-service.railway.app/api/docs
   ```

### Troubleshooting

#### Build Failed

1. Controlla i log di build in Railway Dashboard
2. Verifica che `requirements.txt` sia valido:
   ```bash
   pip install -r requirements.txt
   ```

#### Start Failed

1. Verifica che tutte le env variables siano configurate
2. Controlla i log di runtime:
   ```bash
   railway logs
   ```

#### Import Errors

Se vedi errori tipo `ModuleNotFoundError`:
- Verifica che tutti i moduli siano in `requirements.txt`
- Controlla che i path in `start_api_server.py` siano corretti

### Struttura Directory

```
BE_py/
├── api/
│   ├── main.py          # FastAPI app entry point
│   ├── routers/         # API routes
│   └── models/          # Pydantic models
├── AI/                  # AI/ML logic
├── chains/              # LangChain chains
├── db/                  # Database utilities
├── requirements.txt     # Python dependencies
├── railway.json         # Railway config
├── Procfile            # Start command
├── runtime.txt         # Python version
└── start_api_server.py # Entry point script
```

### Port Binding

Railway assegna automaticamente una porta tramite la variabile d'ambiente `$PORT`.
Il server FastAPI è configurato per leggere questa variabile.

### Logs

Visualizza i log in tempo reale:
```bash
railway logs --follow
```

### Rollback

In caso di problemi:
```bash
railway rollback
```

### Performance Tips

1. **Health Checks**: Railway usa `/health` endpoint per monitoring
2. **Timeout**: Configurato timeout keep-alive 600s per operazioni AI lunghe
3. **Restart Policy**: ON_FAILURE con max 10 retry

## 🚀 Quick Start

1. Commit file di config:
   ```bash
   cd BE_py
   git add railway.json Procfile runtime.txt .railwayignore
   git commit -m "feat: Railway deployment config"
   git push
   ```

2. Railway auto-deploys on push to `main`

3. Configura env variables nel dashboard

4. Verifica deployment: `https://your-service.railway.app/health`

---

**Last Updated**: 11 October 2025
**Railway Config Version**: 1.0.0
