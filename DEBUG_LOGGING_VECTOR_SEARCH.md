# Debug Logging for Vector Search - Railway Investigation

**Date**: 13 October 2025, 23:40 CEST
**Status**: ✅ LOGGING ADDED - Ready for Railway Testing
**Priority**: HIGH

---

## 🎯 Objective

Add comprehensive debug logging to `cv_pipelines.py` to investigate why `AnalysisCV.run()` returns errors on Railway:
- `KeyError('role')`
- `IndexError('list index out of range')`

Despite successful extraction (28 skills found, role identified, 9755 tokens used).

---

## 🔍 Root Cause Hypothesis

Based on Railway logs analysis:
1. **Vector Search Format Mismatch**: `identifiers` array might be empty on Railway
2. **Role Dict Structure**: Role result missing expected 'role' key
3. **Environment Differences**: Qdrant/LLM behavior differs between local and Railway

---

## ✅ Changes Applied

### File Modified

**Path**: `/home/mgiurelli/sviluppo/moobee/BE_py/nuove funzioni/AI/cv_skills_extractor/cv_pipelines.py`

### 1. Vector Search Debug Logging (Lines 817-934)

**Method**: `CVSkillsPipeline._vector_suggest()`

**Logging Added**:
```python
logger.info(f"[VECTOR SEARCH DEBUG] Starting vector search for {len(enriched)} skills")
logger.info(f"[VECTOR SEARCH DEBUG] Collection: {self.collection_name}, k={self.vector_k}")

# Per ogni skill:
logger.info(f"[VECTOR SEARCH DEBUG] Processing skill: '{sname}' (type: {stype})")
logger.info(f"[VECTOR SEARCH DEBUG]   Query length: {len(q)} chars")
logger.info(f"[VECTOR SEARCH DEBUG]   Calling vqc.extract(item='{sname}', query=..., use_hyde=False)")

# After vqc.extract():
logger.info(f"[VECTOR SEARCH DEBUG]   ✅ vqc.extract() returned successfully")
logger.info(f"[VECTOR SEARCH DEBUG]   Result type: {type(result)}")
logger.info(f"[VECTOR SEARCH DEBUG]   Result keys: {result.keys()}")
logger.info(f"[VECTOR SEARCH DEBUG]   Result['matched_skill']: {result.get('matched_skill')}")

logger.info(f"[VECTOR SEARCH DEBUG]   Identifiers type: {type(identifiers)}")
logger.info(f"[VECTOR SEARCH DEBUG]   Identifiers count: {len(identifiers)}")
if len(identifiers) > 0:
    logger.info(f"[VECTOR SEARCH DEBUG]   First identifier keys: {identifiers[0].keys()}")
else:
    logger.warning(f"[VECTOR SEARCH DEBUG]   ⚠️ EMPTY identifiers list!")

# Try/catch for IndexError:
try:
    control = [self._same_ci(result["matched_skill"], identifier[self.entity_name]) for identifier in identifiers]
    logger.info(f"[VECTOR SEARCH DEBUG]   Control checks: {control}")
except KeyError as ke:
    logger.error(f"[VECTOR SEARCH DEBUG]   ❌ KeyError: {ke}")
except IndexError as ie:
    logger.error(f"[VECTOR SEARCH DEBUG]   ❌ IndexError: {ie}")
    logger.error(f"[VECTOR SEARCH DEBUG]   Likely cause: identifiers list is empty")
    raise
```

**Key Points**:
- Logs every skill processed
- Shows vector search result structure
- Catches IndexError/KeyError with detailed context
- Identifies empty identifiers array (suspected root cause)

---

### 2. Role Extraction Debug Logging (Lines 472-532)

**Method**: `ExtractRoleSeniority._run_match()`

**Logging Added**:
```python
logger.info(f"[ROLE MATCH DEBUG] ========== Starting _run_match ==========")
logger.info(f"[ROLE MATCH DEBUG] Input role_seniority_dict: {role_seniority_dict}")
logger.info(f"[ROLE MATCH DEBUG] subtrack value: {subtrack_value}")

# Direct match attempt:
logger.info(f"[ROLE MATCH DEBUG] Match result: {match}")

if match:
    logger.info(f"[ROLE MATCH DEBUG] ✅ Direct match found!")
else:
    logger.info(f"[ROLE MATCH DEBUG] ❌ No direct match - trying RAG...")
    logger.info(f"[ROLE MATCH DEBUG] Calling _enrich_missing for role...")
    logger.info(f"[ROLE MATCH DEBUG] Extended_Description length: {len(aux_dict.get('Extended_Description', ''))} chars")
    logger.info(f"[ROLE MATCH DEBUG] Calling _vector_suggest for role...")
    logger.info(f"[ROLE MATCH DEBUG] RAG result: {rag_result}")
```

**Key Points**:
- Shows full role_seniority_dict structure
- Tracks direct match vs RAG fallback
- Logs RAG result structure (where KeyError might occur)

---

### 3. Pipeline Result Assembly (Lines 193-227, 249-292, 310-364)

**Methods**:
- `AnalysisCV._run_role()` - Wraps role pipeline output
- `AnalysisCV._run_skills()` - Wraps skills pipeline output
- `AnalysisCV._run_both_parallel()` - Parallel execution
- `AnalysisCV._inner()` - Final result assembly

**Logging Added**:
```python
# _run_role():
logger.info(f"[ANALYSIS CV DEBUG] Role pipeline output: {out}")
logger.info(f"[ANALYSIS CV DEBUG] ✅ _run_role returning: {result}")

# _run_skills():
logger.info(f"[ANALYSIS CV DEBUG] Skills['extracted_skills'] count: {len(out.get('extracted_skills', []))}")

# _run_both_parallel():
logger.info(f"[ANALYSIS CV DEBUG] Task '{name}' result keys: {res.keys()}")
logger.info(f"[ANALYSIS CV DEBUG] Parallel execution complete. Results keys: {results.keys()}")

# _inner():
logger.info(f"[ANALYSIS CV DEBUG] Result structure check:")
logger.info(f"[ANALYSIS CV DEBUG]   - 'role' key present: {has_role}")
logger.info(f"[ANALYSIS CV DEBUG]   - 'skills' key present: {has_skills}")
if not has_role:
    logger.error(f"[ANALYSIS CV DEBUG]   ❌ 'role' key MISSING in result!")
if not has_skills:
    logger.error(f"[ANALYSIS CV DEBUG]   ❌ 'skills' key MISSING in result!")
```

**Key Points**:
- Tracks exactly where 'role' and 'skills' keys are added
- Identifies if keys are missing before returning to Node.js
- Shows full result structure before final return

---

## 🧪 Testing Strategy

### Step 1: Deploy to Railway

```bash
cd /home/mgiurelli/sviluppo/moobee/BE_py

# Commit changes
git add "nuove funzioni/AI/cv_skills_extractor/cv_pipelines.py"
git add DEBUG_LOGGING_VECTOR_SEARCH.md

git commit -m "debug: Add comprehensive logging for Railway vector search investigation

- Add detailed logging in CVSkillsPipeline._vector_suggest()
- Log vector search results, identifiers structure, and control checks
- Add role extraction logging in ExtractRoleSeniority._run_match()
- Track result assembly in AnalysisCV._run_role/skills/parallel/_inner()
- Catch IndexError/KeyError with context for debugging
- Investigate why identifiers array might be empty on Railway

Related: RAILWAY_ANALYSISCV_ERROR_INVESTIGATION.md"

git push origin main  # Triggers Railway auto-deploy
```

### Step 2: Monitor Railway Logs

**After deployment** (~2-3 min build time):

```bash
# Railway dashboard → BE_py service → Logs
# Watch for deployment success:
# "Uvicorn running on http://0.0.0.0:8001"
```

### Step 3: Upload Test CV

**From Frontend** or **via curl**:
- Upload same CV (Paola Tirelli) that caused errors before
- Watch Railway logs in real-time

### Step 4: Analyze Log Output

**Look for these patterns**:

**✅ Success Pattern**:
```
[VECTOR SEARCH DEBUG] Starting vector search for 15 skills
[VECTOR SEARCH DEBUG] Processing skill: 'Python' (type: TECHNICAL_TOOLS_AND_TECHNOLOGIES)
[VECTOR SEARCH DEBUG]   Identifiers count: 5
[VECTOR SEARCH DEBUG]   First identifier keys: dict_keys(['id', 'Skill', 'Category'])
[VECTOR SEARCH DEBUG]   Control checks: [True, False, False, False, False]
[VECTOR SEARCH DEBUG]   ✅ Match found!
[ANALYSIS CV DEBUG] ✅ _run_skills returning with 'skills' key
[ANALYSIS CV DEBUG]   - 'role' key present: True
[ANALYSIS CV DEBUG]   - 'skills' key present: True
```

**❌ Error Pattern (Expected)**:
```
[VECTOR SEARCH DEBUG] Starting vector search for 15 skills
[VECTOR SEARCH DEBUG] Processing skill: 'Python' (type: TECHNICAL_TOOLS_AND_TECHNOLOGIES)
[VECTOR SEARCH DEBUG]   Identifiers count: 0  # ← PROBLEM!
[VECTOR SEARCH DEBUG]   ⚠️ EMPTY identifiers list!
[VECTOR SEARCH DEBUG]   ❌ IndexError: list index out of range
[VECTOR SEARCH DEBUG]   Likely cause: identifiers list is empty

OR

[ROLE MATCH DEBUG] RAG result type: <class 'dict'>
[ROLE MATCH DEBUG] RAG result keys: dict_keys(['matched_sub_role', 'id_sub_role'])  # ← MISSING 'role' key!
[ANALYSIS CV DEBUG]   ❌ 'role' key MISSING in result!
```

---

## 📊 Expected Findings

### Hypothesis 1: Empty Identifiers Array

**If logs show**:
```
[VECTOR SEARCH DEBUG]   Identifiers count: 0
```

**Root Cause**: Qdrant vector search returns empty results on Railway
**Possible Reasons**:
1. Qdrant collection not properly initialized
2. Different Qdrant version/config on Railway
3. Network timeout between Railway and Qdrant
4. Embedding model mismatch

**Fix**:
- Check Qdrant connection string in Railway env vars
- Verify collection exists: `collection_name="extended_descriptions_skills"`
- Test Qdrant directly from Railway container

---

### Hypothesis 2: Missing 'role' Key in RAG Result

**If logs show**:
```
[ROLE MATCH DEBUG] RAG result keys: dict_keys(['matched_sub_role', 'id_sub_role'])
```

**Root Cause**: Role matching returns dict without 'role' key
**Expected Keys**: `['role', 'id_role', 'id_sub_role', 'matched_role', 'matched_sub_role']`

**Fix**:
- Update `_run_match()` to always include 'role' key
- Add default value if missing:
  ```python
  rag_result.setdefault("role", role_seniority_dict["role"])
  ```

---

### Hypothesis 3: Async Race Condition

**If logs show**:
```
[ANALYSIS CV DEBUG] Task 'skills' succeeded
[ANALYSIS CV DEBUG] Task 'role' succeeded
[ANALYSIS CV DEBUG]   - 'role' key present: False  # ← WTF?
```

**Root Cause**: Parallel execution causes result dict corruption
**Fix**: Switch to sequential execution temporarily to test

---

## 🔧 Cleanup After Investigation

Once root cause identified, **remove debug logs**:

```python
# Remove all lines with:
logger.info(f"[VECTOR SEARCH DEBUG]...")
logger.info(f"[ROLE MATCH DEBUG]...")
logger.info(f"[ANALYSIS CV DEBUG]...")
```

**Keep only**:
- Error logging (logger.error)
- Essential info logs (e.g., "Skills extracted: 28")

---

## 📝 Success Criteria

- [ ] Identify exact line where IndexError occurs
- [ ] Confirm if identifiers array is empty on Railway
- [ ] Determine why Qdrant returns empty results (if applicable)
- [ ] Identify missing keys in role result dict (if applicable)
- [ ] Compare local vs Railway behavior
- [ ] Propose concrete fix based on findings

---

## 📚 Related Documentation

- `RAILWAY_ANALYSISCV_ERROR_INVESTIGATION.md` - Original investigation plan
- `BUGFIX_RAILWAY_ERROR_HANDLING.md` - Error handling fix (completed)
- `BE_py/AI/core/AI_vector_query.py` - VectorQueryChain implementation
- `BE_py/db/skills_roles/matching.py` - Database matching logic

---

**Next Steps**:
1. Commit and push to Railway
2. Monitor deployment logs
3. Upload test CV
4. Analyze debug output
5. Identify root cause
6. Apply targeted fix
7. Remove debug logs
8. Document solution

---

**Author**: Claude Code (Sonnet 4.5)
**Last Updated**: 13 October 2025, 23:40 CEST
