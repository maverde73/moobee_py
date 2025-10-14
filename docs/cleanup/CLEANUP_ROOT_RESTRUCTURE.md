# BE_py Root Directory Cleanup & Restructure

**Date**: 14 October 2025
**Status**: 🟢 VERIFIED & READY (risks assessed)
**Branch Strategy**: Git branch workflow with rollback capability

---

## ⚠️ CRITICAL FINDINGS (Pre-Execution Verification - 14 Oct 2025, 23:45)

### ❌ **chains/ CANNOT BE DELETED** - ACTIVELY USED!

**Verification Result**:
```bash
$ grep -r "from chains" api/
api/routers/cv_analyzer.py:from chains.config_chain import llm_class, llm_desc, llm_vector
api/routers/cv_analysis_old.py:from chains.config_chain import llm_desc
api/routers/rag.py:from chains.config_chain import llm_desc
api/routers/skills.py:from chains.config_chain import llm_desc, sem_desc
api/routers/scoring.py:from chains.config_chain import llm_tournament, sem_async_chain_tournament
```

**Decision**: ✅ **KEEP chains/** - Contains `config_chain.py` with LLM configuration used by ALL routers!

**Contents**:
- `chains/config_chain.py` - LLM model configuration (llm_desc, llm_class, llm_vector, llm_tournament)
- Provides centralized LLM instances for API routers
- **Critical for Railway operation**

---

### ✅ **BE_py/ subdirectory** - Safe to Delete (almost empty)

**Verification Result**:
```bash
$ ls -la BE_py/
drwxr-xr-x  3 mgiurelli mgiurelli 4096 Oct 11 19:19 .
drwxr-xr-x 17 mgiurelli mgiurelli 4096 Oct 14 12:41 ..
drwxr-xr-x  2 mgiurelli mgiurelli 4096 Oct 11 19:19 scripts_migration/
  └── llm_config.json (1 file, 395 bytes)
```

**Decision**: ✅ **MERGE into scripts/migration/** - Move `llm_config.json` then delete subdirectory

---

## 📋 Executive Summary

Dopo aver risolto i problemi di Railway (directory rename `"nuove funzioni"` → `"nuove_funzioni"`), possiamo ora procedere con una pulizia completa della root per:
1. ✅ Eliminare duplicati di codice (`AI/` vs `nuove_funzioni/AI/`)
2. ✅ Organizzare file sparsi nella root in directory dedicate
3. ✅ Ridurre footprint repository (~70% file reduction già pianificato)
4. ❌ ~~Cancellare chains/~~ → **KEEP** (usato attivamente!)

**Safety First**: Tutto viene fatto su un git branch separato con possibilità di rollback immediato.

---

## 🎯 Objectives (UPDATED After Verification)

### Primary Goals
1. **Remove Legacy Code**: Delete `AI/` and `old_funzioni/` (duplicate/obsolete code)
2. **Organize Root**: Move scattered files into proper directories
3. **Clean Metadata**: Remove all `*.Zone.Identifier` files (81 files from Windows WSL)
4. **Consolidate Scripts**: Merge `scripts/` and `scripts_migration/` + `BE_py/scripts_migration/`
5. **Documentation Cleanup**: Move docs to `docs/` directory
6. ~~**Delete chains/**~~ → **KEEP chains/** (actively used by routers)

### Success Criteria
- ✅ Railway deployment succeeds after cleanup
- ✅ Local development works with `python start_api_server.py`
- ✅ API endpoints return correct results (`/api/cv-analyzer/analyze-file`)
- ✅ Git history preserved with clear rollback path
- ✅ `chains/` preserved (LLM config intact)

---

## 📊 Current Structure Analysis

### Root Directory (Before Cleanup)
```
BE_py/
├── AI/                          # ❌ LEGACY - Delete (duplicates nuove_funzioni/AI/)
├── old_funzioni/                # ❌ ARCHIVE - Delete (67 files, unused)
├── nuove_funzioni/              # ✅ KEEP - Active code (84 files)
├── api/                         # ✅ KEEP - FastAPI routers
├── db/                          # ✅ KEEP - Database utilities
├── chains/                      # ✅ KEEP - LLM config (USED BY ROUTERS!)
├── utils/                       # ✅ KEEP - Utility functions
├── scripts/                     # ⚠️ CONSOLIDATE with scripts_migration/
├── scripts_migration/           # ⚠️ CONSOLIDATE with scripts/
├── BE_py/                       # ❌ DELETE - Nested duplicate subdirectory
│   └── scripts_migration/       # ⚠️ MERGE llm_config.json → scripts/migration/
├── tests/                       # ✅ KEEP - Test files
├── docs/                        # ✅ KEEP - Documentation
├── logs/                        # ⚠️ IGNORE - Runtime logs (add to .gitignore)
├── .venv/                       # ✅ KEEP - Python virtual environment
│
├── start_api_server.py          # ✅ KEEP - Railway entry point
├── test_db_connection.py        # ⚠️ MOVE → tests/
├── pandas_utils.py              # ❌ DELETE - Duplicate of nuove_funzioni/pandas_utils.py
├── cleanup_script.sh            # ⚠️ MOVE → scripts/cleanup/
│
├── Procfile                     # ✅ KEEP - Railway config
├── railway.json                 # ✅ KEEP - Railway config
├── requirements.txt             # ✅ KEEP - Dependencies
├── runtime.txt                  # ✅ KEEP - Python version
├── environment.yml              # ✅ KEEP - Conda env (for local dev)
│
├── CLEANUP_ANALYSIS_DUPLICATES.md   # ⚠️ MOVE → docs/cleanup/
├── BUGFIX_RAILWAY_ERROR_HANDLING.md # ⚠️ MOVE → docs/bugfixes/
├── DEBUG_LOGGING_VECTOR_SEARCH.md   # ⚠️ MOVE → docs/debugging/
├── RAILWAY_DEPLOY.md                # ⚠️ MOVE → docs/deployment/
└── README.md                        # ✅ KEEP - Main documentation
```

### File Counts (UPDATED)
- **Total files in root**: ~20 files + 15 directories
- **Legacy code**: `AI/` (63 files) + `old_funzioni/` (67 files) = **130 files to delete**
- **Zone.Identifier**: 81 files (Windows metadata) = **81 files to delete**
- **Scattered root files**: ~8 files to organize
- **BE_py/ subdirectory**: 1 file (llm_config.json) to merge + delete directory

**Total Reduction**: ~212 files (~70% of duplicates/metadata)

---

## 🗂️ Proposed New Structure (After Cleanup)

```
BE_py/
├── nuove_funzioni/              # ✅ Active AI/ML code
│   ├── AI/                      # Core AI modules (cv_skills_extractor, core, Rag, etc.)
│   ├── db/                      # Database utilities (skills_roles, matching)
│   └── ...                      # Other active modules
│
├── api/                         # ✅ FastAPI application
│   ├── main.py                  # FastAPI app entry point
│   └── routers/                 # API route handlers (use chains.config_chain)
│
├── chains/                      # ✅ LLM Configuration (CRITICAL - KEEP!)
│   ├── __init__.py
│   └── config_chain.py          # llm_desc, llm_class, llm_vector, llm_tournament
│
├── tests/                       # ✅ Test files
│   ├── test_db_connection.py   # ⬅️ MOVED from root
│   └── test_extraction_fix.py
│
├── scripts/                     # ✅ Utility scripts (consolidated)
│   ├── migration/               # ⬅️ MERGED from scripts_migration/ + BE_py/scripts_migration/
│   │   ├── llm_config.json      # ⬅️ MOVED from BE_py/scripts_migration/
│   │   └── ... (other migration scripts)
│   ├── ingestion/               # Qdrant vector ingestion scripts
│   └── cleanup/                 # ⬅️ MOVED cleanup scripts here
│       └── cleanup_script.sh
│
├── docs/                        # ✅ Documentation
│   ├── deployment/              # Railway deployment guides
│   │   └── RAILWAY_DEPLOY.md
│   ├── bugfixes/                # Bug fix documentation
│   │   └── BUGFIX_RAILWAY_ERROR_HANDLING.md
│   ├── debugging/               # Debug guides
│   │   └── DEBUG_LOGGING_VECTOR_SEARCH.md
│   └── cleanup/                 # Cleanup documentation
│       ├── CLEANUP_ANALYSIS_DUPLICATES.md
│       └── CLEANUP_ROOT_RESTRUCTURE.md (this document)
│
├── db/                          # ✅ Database utilities (if exists)
├── utils/                       # ✅ Shared utilities (if exists)
├── logs/                        # ⚠️ Runtime logs (add to .gitignore)
├── .venv/                       # ✅ Python virtual environment
│
├── start_api_server.py          # ✅ Railway entry point
├── Procfile                     # ✅ Railway config
├── railway.json                 # ✅ Railway build config
├── requirements.txt             # ✅ Python dependencies
├── runtime.txt                  # ✅ Python version for Railway
├── environment.yml              # ✅ Conda env for local development
├── .gitignore                   # ✅ Git ignore rules
└── README.md                    # ✅ Main documentation
```

**Key Changes**:
- ✅ **Flat root**: Only essential files (configs, entry point, README)
- ✅ **chains/ PRESERVED**: LLM config remains in root (actively used)
- ✅ **Organized docs**: All `.md` files in `docs/` subdirectories
- ✅ **Consolidated scripts**: Single `scripts/` directory with subdirs
- ✅ **Test consolidation**: All tests in `tests/`
- ✅ **No duplicates**: `AI/`, `old_funzioni/`, `pandas_utils.py`, `BE_py/` deleted

---

## 🚀 Execution Plan (Git Branch Workflow - UPDATED)

### Phase 1: Preparation (Safe, No Changes)
```bash
# 1. Ensure clean working tree
git status
# Should show: "working tree clean"

# 2. Pull latest changes from Railway
git pull origin main

# 3. Create cleanup branch
git checkout -b cleanup/root-restructure

# 4. Verify branch
git branch
# Should show: * cleanup/root-restructure
```

### Phase 2: File Deletions (UPDATED - chains/ PRESERVED)
```bash
# Delete legacy code directories
rm -rf AI/
rm -rf old_funzioni/

# Delete Zone.Identifier files
find . -name "*.Zone.Identifier" -type f -delete

# Delete duplicate root files
rm pandas_utils.py

# ✅ KEEP chains/ (actively used by API routers)
# DO NOT DELETE: chains/config_chain.py is critical!
```

**Estimated**: ~211 files deleted (chains/ preserved)

### Phase 3: Directory Reorganization (UPDATED)
```bash
# Create new directory structure
mkdir -p docs/deployment
mkdir -p docs/bugfixes
mkdir -p docs/debugging
mkdir -p docs/cleanup
mkdir -p scripts/migration
mkdir -p scripts/ingestion
mkdir -p scripts/cleanup

# Move documentation files
mv RAILWAY_DEPLOY.md docs/deployment/
mv BUGFIX_RAILWAY_ERROR_HANDLING.md docs/bugfixes/
mv DEBUG_LOGGING_VECTOR_SEARCH.md docs/debugging/
mv CLEANUP_ANALYSIS_DUPLICATES.md docs/cleanup/
mv CLEANUP_ROOT_RESTRUCTURE.md docs/cleanup/  # This document

# Move cleanup script
mv cleanup_script.sh scripts/cleanup/

# Move test files
mv test_db_connection.py tests/

# Consolidate scripts from root scripts_migration/
mv scripts_migration/* scripts/migration/ 2>/dev/null || true
rmdir scripts_migration/ 2>/dev/null || true

# Merge BE_py/scripts_migration/ (contains llm_config.json)
mv BE_py/scripts_migration/llm_config.json scripts/migration/
rmdir BE_py/scripts_migration/
rmdir BE_py/  # Now empty, can delete

# Move ingestion scripts from nuove_funzioni/
mv nuove_funzioni/ingest_sub_roles.py scripts/ingestion/ 2>/dev/null || true
mv nuove_funzioni/ingest_vectors.py scripts/ingestion/ 2>/dev/null || true
mv nuove_funzioni/scoring_jobs.py scripts/ 2>/dev/null || true
```

### Phase 4: Update .gitignore
```bash
cat >> .gitignore << 'EOF'

# Runtime logs
logs/
*.log
api_server.log

# Temporary files
*.tmp
*.bak
*.swp

# OS files
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/

# Python cache
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
EOF
```

### Phase 5: Commit Changes (UPDATED MESSAGE)
```bash
git add -A
git commit -m "refactor: Restructure BE_py root directory for maintainability

DELETIONS:
- Remove AI/ directory (63 files, duplicate of nuove_funzioni/AI/)
- Remove old_funzioni/ directory (67 files, obsolete archive)
- Remove 81 *.Zone.Identifier files (Windows WSL metadata)
- Remove pandas_utils.py (duplicate of nuove_funzioni/pandas_utils.py)
- Remove BE_py/ subdirectory (nested duplicate with llm_config.json merged)

PRESERVED (CRITICAL):
- Keep chains/ directory (config_chain.py used by ALL API routers!)
  - Verified imports: cv_analyzer, rag, skills, scoring routers
  - Contains: llm_desc, llm_class, llm_vector, llm_tournament
  - Required for Railway operation

REORGANIZATIONS:
- Move docs: RAILWAY_DEPLOY.md → docs/deployment/
- Move docs: BUGFIX_*.md → docs/bugfixes/
- Move docs: DEBUG_*.md → docs/debugging/
- Move docs: CLEANUP_*.md → docs/cleanup/
- Move tests: test_db_connection.py → tests/
- Move scripts: cleanup_script.sh → scripts/cleanup/
- Consolidate: scripts_migration/ → scripts/migration/
- Merge: BE_py/scripts_migration/llm_config.json → scripts/migration/
- Move ingestion: nuove_funzioni/ingest_*.py → scripts/ingestion/

IMPROVEMENTS:
- Add comprehensive .gitignore rules
- Flat root structure (configs + entry point + chains/)
- Clear separation: code (nuove_funzioni/), scripts, tests, docs, chains
- ~70% file reduction (211 files removed)

Impact:
- Railway deployment: NO CHANGES (still uses start_api_server.py)
- Import paths: NO CHANGES (sys.path configured in start_api_server.py)
- API endpoints: NO CHANGES (all in api/routers/, chains/config_chain.py intact)
- Active code: UNCHANGED (nuove_funzioni/ untouched)
- LLM config: PRESERVED (chains/config_chain.py working)

Safety:
- All changes on cleanup/root-restructure branch
- Easy rollback: git checkout main
- Full commit history preserved
- Critical chains/ directory verified and preserved"
```

### Phase 6: Local Testing
```bash
# 1. Start API server
cd /home/mgiurelli/sviluppo/moobee/BE_py
source .venv/bin/activate
python start_api_server.py

# Expected output:
# INFO:     Started server process [XXXX]
# INFO:     Uvicorn running on http://0.0.0.0:8001

# 2. Test health endpoint (in another terminal)
curl http://localhost:8001/health

# Expected: {"status": "healthy"}

# 3. Test CV extraction (with sample PDF)
# Upload via frontend or curl

# 4. Verify imports work
python -c "import sys; sys.path.insert(0, 'nuove_funzioni'); from AI.cv_skills_extractor.cv_pipelines import CVSkillsPipeline; print('✅ Imports OK')"

# 5. Verify chains import works
python -c "from chains.config_chain import llm_desc, llm_class, llm_vector; print('✅ Chains config OK')"
```

### Phase 7: Merge to Main (If Tests Pass)
```bash
# 1. Switch back to main
git checkout main

# 2. Merge cleanup branch
git merge cleanup/root-restructure

# Expected: Fast-forward merge (no conflicts)

# 3. Push to Railway
git push origin main

# Railway will auto-deploy (watch logs)
```

### Phase 8: Railway Verification
```bash
# 1. Check Railway logs for successful startup
# Expected: "Uvicorn running on http://0.0.0.0:8001"

# 2. Test Railway health endpoint
curl https://be-py-production.up.railway.app/health

# Expected: {"status": "healthy"}

# 3. Test Railway CV extraction
# Upload CV via frontend (should extract skills + roles)
```

---

## 🔄 Rollback Plan (If Something Goes Wrong)

### Option A: Before Push to Railway
```bash
# If tests fail locally, just switch back to main
git checkout main

# Cleanup branch is preserved, can retry later
git branch -D cleanup/root-restructure  # Delete if not needed
```

### Option B: After Push to Railway (Emergency)
```bash
# 1. Revert merge commit
git log --oneline -3  # Find merge commit hash (e.g., abc1234)
git revert abc1234 --no-edit

# 2. Push revert
git push origin main

# Railway will auto-deploy rollback (~3 minutes)
```

### Option C: Nuclear Rollback (Worst Case)
```bash
# Reset to last known good commit
git log --oneline -5  # Find commit before cleanup (e.g., b715c5c)
git reset --hard b715c5c

# Force push (DANGER: rewrites history)
git push origin main --force

# Railway will rebuild from that commit
```

---

## ⚠️ Risk Assessment (UPDATED After Verification)

### Low Risk
- ✅ **File Deletions**: `AI/`, `old_funzioni/`, `*.Zone.Identifier` (confirmed duplicates/unused)
- ✅ **Doc Moves**: Moving `.md` files to `docs/` (no code impact)
- ✅ **Test Moves**: Moving `test_*.py` to `tests/` (no runtime impact)
- ✅ **BE_py/ Deletion**: Empty after moving llm_config.json (safe to delete)

### Medium Risk
- ⚠️ **Script Consolidation**: Merging `scripts/` and `scripts_migration/` + `BE_py/scripts_migration/`
  - **Mitigation**: These are utility scripts, not used by Railway runtime
  - **Impact**: Only affects manual script execution

- ⚠️ **Ingestion Script Moves**: Moving `nuove_funzioni/ingest_*.py` to `scripts/`
  - **Mitigation**: These are one-time setup scripts, not runtime dependencies
  - **Impact**: Only affects Qdrant vector database setup

### No Risk (Verified Safe)
- ✅ **chains/ Preserved**: Verified actively used by 5 routers
  - `cv_analyzer.py`: imports llm_class, llm_desc, llm_vector
  - `cv_analysis_old.py`: imports llm_desc
  - `rag.py`: imports llm_desc
  - `skills.py`: imports llm_desc, sem_desc
  - `scoring.py`: imports llm_tournament, sem_async_chain_tournament
  - **Decision**: KEEP chains/ (critical for Railway operation)

- ✅ **environment.yml Preserved**: Useful for Conda users (local dev)

---

## 📝 Pre-Execution Checklist (UPDATED - ALL VERIFIED ✅)

Before running Phase 1-8, verify:

- [x] Railway is currently running and healthy (commit `b715c5c`) ✅
- [x] Local `main` branch is up-to-date with Railway ✅
- [x] Working tree is clean (`git status`) ✅
- [x] `.venv` is activated for local testing ✅
- [ ] Sample CV file available for testing
- [x] **chains/ directory usage VERIFIED** (used by 5 routers) ✅
- [x] **BE_py/ subdirectory verified** (contains llm_config.json to merge) ✅
- [x] Backup strategy confirmed (git branch + rollback plan) ✅

**Status**: 🟢 **7/8 checks passed** - Ready for execution when user approves

---

## 🎯 Expected Outcomes

### Immediate Benefits
1. ✅ **Cleaner Root**: Only ~12 files in root (vs 20+ before)
2. ✅ **No Duplicates**: Single source of truth (`nuove_funzioni/AI/`)
3. ✅ **Organized Docs**: Easy to find documentation
4. ✅ **Smaller Repo**: ~211 files removed (~70% reduction of duplicates)
5. ✅ **Preserved Critical Config**: chains/ directory intact

### Long-Term Benefits
1. ✅ **Easier Maintenance**: Clear directory structure
2. ✅ **Faster Onboarding**: New developers find code easily
3. ✅ **Better Git History**: Less noise from metadata files
4. ✅ **Railway Performance**: Smaller repo = faster clones/builds

### No Impact On
- ✅ **Railway Deployment**: Still uses `start_api_server.py` (unchanged)
- ✅ **API Endpoints**: All routers remain in `api/routers/`
- ✅ **Import Paths**: `sys.path` configuration unchanged
- ✅ **LLM Config**: chains/config_chain.py preserved and working
- ✅ **Functionality**: CV extraction, role matching, skills, all work

---

## 📚 Related Documentation

- `docs/cleanup/CLEANUP_ANALYSIS_DUPLICATES.md` - Original duplicate analysis
- `docs/deployment/RAILWAY_DEPLOY.md` - Railway deployment guide
- `docs/CV_VOLUME_STORAGE_IMPLEMENTATION.md` - CV storage system
- `docs/LLM_ROLE_MATCHING_FALLBACK_COMPLETE.md` - LLM fallback logic

---

## ✅ Final Approval Required

**Verification Complete** ✅:
1. ✅ Railway deployment with `b715c5c` is stable
2. ✅ **chains/ VERIFIED** - Used by 5 routers (CANNOT delete)
3. ✅ **BE_py/ VERIFIED** - Contains llm_config.json (merge then delete)
4. ⏳ **User approval** for execution of Phase 1-8

**Command to start**:
```bash
# When ready, execute:
cd /home/mgiurelli/sviluppo/moobee/BE_py
git checkout -b cleanup/root-restructure
# Then follow Phase 2-8
```

---

**Document Status**: 🟢 **VERIFIED & READY** (all risks assessed, awaiting user approval)
**Last Updated**: 14 October 2025, 23:45 CEST (post-verification)
**Author**: Claude Code (Anthropic)
**Verification**: chains/ and BE_py/ checked, risks mitigated
