# AI-Powered Role Mapper - Quick Start

**Last Updated**: 3 October 2025, 00:15

## 📋 Migration 016 Summary (CATEGORIZED VERSION - READY FOR PRODUCTION)

✅ **Status**: ✅ **READY FOR EXECUTION**
🤖 **AI Model**: GPT-5 (OpenAI)
📊 **Success Rate**: 36/36 roles (100% success)
🎯 **Avg Confidence**: 0.88 (88%)
💰 **Cost**: ~$0.70
⏱️ **Processing Time**: 13:54 minutes (~23s/role)
🔍 **Search Method**: By role name with HIERARCHICAL CATEGORIZATION
🏗️ **Architecture**: Broader parent categories (no identical matches)

## 📁 Files in this Directory

### AI Mapper Tool
- `ai_role_mapper.py` - Python script for AI-powered role classification
- `llm_config.json` - LLM configuration (GPT-4o/Claude)

### Input Data
- `roles_to_migrate.json` - Original 36 role IDs (24 invalid)
- `roles_to_migrate_valid.json` - Validated 12 role IDs ✅

### AI Output (3 Versions Generated)
- `migration_mapping_by_name.json` - GPT-4o results (identical matches)
- `migration_mapping_gpt5.json` - GPT-5 results (identical matches)
- `migration_mapping_categorized.json` - **GPT-5 CATEGORIZED** ✅ (PRODUCTION VERSION)

### SQL Migration (CATEGORIZED VERSION)
- `016_migrate_roles_categorized.sql` - **Main migration script** ✅
- `016_rollback_categorized.sql` - **Rollback procedure** ✅

### Legacy SQL (Identical Matches - NOT RECOMMENDED)
- `016_migrate_all_roles_to_subroles.sql` - Old version (identical matches)
- `016_rollback_complete.sql` - Old rollback

### Logs
- `ai_role_mapper.log` - Execution logs
- `mapper_output.log` - Console output

## 🚀 Quick Execution (CATEGORIZED VERSION)

### Step 1: Review AI Categorization

```bash
# View categorized mapping with confidence scores
cat migration_mapping_categorized.json | jq '.migrations[] | {
  specific_role: .old_role_name,
  category: .parent_role_name,
  display: .nameknown,
  confidence: .confidence,
  synonyms: .synonyms[0:3]
}' | less

# Check confidence distribution
cat migration_mapping_categorized.json | jq '.migrations[] | .confidence' | sort -n

# View low confidence roles (<0.80)
cat migration_mapping_categorized.json | jq '.migrations[] | select(.confidence < 0.80) | {role: .old_role_name, parent: .parent_role_name, conf: .confidence}'
```

### Step 2: Execute Migration (⚠️ TEST FIRST!)

```bash
# Connect to Railway PostgreSQL
export PGPASSWORD="KprUBCFJONyiwHUxqynQnKWLSsbqCSvz"
psql -h trolley.proxy.rlwy.net -p 12026 -U postgres -d railway

# Run categorized migration
\i 016_migrate_roles_categorized.sql

# Expected output:
# NOTICE:  Inserted 36 new sub-roles starting from ID xxx
# NOTICE:  Created 36 role-subrole mappings...

# Verify results (36 new sub-roles expected)
SELECT COUNT(*) FROM sub_roles
WHERE "Sub_Role" IN (
  'bioinformatics scientists',
  'biostatisticians',
  'blockchain engineers',
  'data scientists',
  'web developers',
  'penetration testers'
  -- ... (36 total)
);
-- Expected: 36

# Verify parent category distribution
SELECT r."Role" as category, COUNT(*) as subrole_count
FROM role_sub_role rsr
JOIN roles r ON rsr.id_role = r.id
JOIN sub_roles sr ON rsr.id_sub_role = sr.id
WHERE sr."Sub_Role" LIKE ANY(ARRAY[
  'bioinformatics scientists',
  'blockchain engineers',
  'data scientists'
])
GROUP BY r."Role"
ORDER BY subrole_count DESC;
```

### Step 3: Rollback (if needed)

```bash
# Rollback categorized migration
psql -h trolley.proxy.rlwy.net -p 12026 -U postgres -d railway -f 016_rollback_categorized.sql

# Verify rollback
SELECT COUNT(*) FROM sub_roles WHERE "Sub_Role" = 'bioinformatics scientists';
-- Expected: 0
```

## 🔧 Re-run AI Mapper (Optional)

If you need to regenerate the mapping:

```bash
# Activate Python environment
source ../.venv/bin/activate

# Set database URL
export DATABASE_URL="postgresql://postgres:KprUBCFJONyiwHUxqynQnKWLSsbqCSvz@trolley.proxy.rlwy.net:12026/railway"

# Run mapper
python ai_role_mapper.py \
  --config llm_config.json \
  --input roles_to_migrate_valid.json \
  --output migration_mapping_final.json
```

## 📊 Migration Results Preview

| Role ID | Old Name | New Sub-Role | Parent | Confidence |
|---------|----------|--------------|--------|------------|
| 1 | network and computer systems administrator | network and computer systems administrators | Same | 100% |
| 32 | web developer | web developers | Same | 100% |
| 44 | software developer | software developers | Same | 100% |
| 51 | model | models | Same | 100% |
| ... | ... | ... | ... | 100% |

**Total**: 12 roles → 12 sub-roles with 60 synonyms (avg 5 per role)

## ⚠️ Important Notes

### Invalid Role IDs (Excluded)
These 24 IDs don't exist in database and were skipped:
```
52, 53, 54, 58, 59, 60, 61, 62, 66, 67, 68, 69,
71, 72, 73, 74, 75, 96, 97, 98, 99, 100, 101, 104
```

### Safety Features
1. ✅ Automatic backup creation (`*_backup_016` tables)
2. ✅ Soft delete (commented out by default)
3. ✅ Employee assignment check
4. ✅ Full rollback support

### Next Steps After Migration
1. Verify new sub-roles in UI dropdowns
2. Test search with new synonyms
3. Check employee role assignments still work
4. Monitor for 7 days, then cleanup backups

## 📚 Full Documentation

See `docs/MIGRATION_016_AI_ROLE_MAPPING_SUMMARY.md` for:
- Complete AI reasoning for each mapping
- Detailed execution instructions
- Cost analysis
- Lessons learned
- Team communication template

## 🆘 Troubleshooting

### Problem: Migration fails with "sub_role already exists"
**Solution**: Run rollback first, then retry migration

### Problem: Employee roles broken after migration
**Solution**: Check `employee_roles` table for old role_id references without sub_role_id

### Problem: AI mapper fails with "DATABASE_URL not found"
**Solution**: Export DATABASE_URL environment variable before running

## 📞 Support

For issues or questions:
1. Check `ai_role_mapper.log` for errors
2. Review `docs/MIGRATION_016_AI_ROLE_MAPPING_SUMMARY.md`
3. Contact development team

---

**Generated by**: AI Role Mapper v1.0
**Last Execution**: 2 October 2025, 22:56:19
**Status**: ✅ Ready for production deployment
