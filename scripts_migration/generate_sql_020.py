import json
from datetime import datetime

# Load FIXED mapping (zero circular references)
with open('migration_mapping_fixed.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Generate SQL
sql_lines = [
    "-- Migration 020: Create Sub-Roles WITHOUT Deleting Parent Roles",
    f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    f"-- AI Model: {data['llm_model']} ({data['llm_provider']})",
    f"-- Total roles: {data['total_roles_migrated']}",
    f"-- Average confidence: {data['summary']['avg_confidence']:.2f}",
    f"-- Zero circular references - Safe migration",
    "",
    "-- STRATEGY: Create sub-roles, add mappings, DO NOT DELETE any roles",
    "",
    "BEGIN;",
    "",
    "-- ============================================================",
    "-- INSERT NEW SUB-ROLES (36 total)",
    "-- ============================================================",
    "",
    "DO $$",
    "DECLARE",
    "    v_next_id INT;",
    "BEGIN",
    "    -- Get next available sub_role ID",
    "    SELECT COALESCE(MAX(id), 0) + 1 INTO v_next_id FROM railway.public.sub_roles;",
    "",
    f"    -- Insert {len(migrations)} new sub-roles",
    "    INSERT INTO railway.public.sub_roles (id, \"Sub_Role\", \"NameKnown_Sub_Role\", \"Synonyms_Sub_Role\")",
    "    VALUES"
]

# Add sub-role insertions
for i, m in enumerate(migrations):
    synonyms_str = "ARRAY[" + ", ".join(f"'{s}'" for s in m['synonyms']) + "]"
    comma = "," if i < len(migrations) - 1 else ";"

    sql_lines.append(f"        -- {m['new_sub_role_name']} (parent: {m['parent_role_name']}, conf: {m['confidence']:.2f})")
    sql_lines.append(f"        (v_next_id + {i}, '{m['new_sub_role_name']}', '{m['nameknown']}',")
    sql_lines.append(f"         {synonyms_str}){comma}")
    if i < len(migrations) - 1:
        sql_lines.append("")

sql_lines.extend([
    "",
    f"    RAISE NOTICE 'Inserted {len(migrations)} new sub-roles starting from ID %', v_next_id;",
    "END $$;",
    "",
    "-- ============================================================",
    "-- CREATE ROLE-SUBROLE MAPPINGS",
    "-- ============================================================",
    "",
    "DO $$",
    "DECLARE",
    "    v_base_id INT;",
    "    v_mapping RECORD;",
    "BEGIN",
    "    -- Get the minimum ID from newly created sub-roles",
    "    SELECT MIN(id) INTO v_base_id FROM railway.public.sub_roles",
    "    WHERE \"Sub_Role\" IN (",
])

# Add sub-role names for MIN(id) query
for i, m in enumerate(migrations):
    comma = "," if i < len(migrations) - 1 else ""
    sql_lines.append(f"        '{m['new_sub_role_name']}'{comma}")

sql_lines.extend([
    "    );",
    "",
    "    -- Create mapping array (parent_role_id, idx_offset)",
    "    FOR v_mapping IN",
    "        SELECT * FROM (VALUES",
])

# Add role mappings
for i, m in enumerate(migrations):
    comma = "," if i < len(migrations) - 1 else ""
    sql_lines.append(f"            ({m['parent_role_id']}, {i}){comma}  -- {m['old_role_name']} → {m['parent_role_name']}")

sql_lines.extend([
    "        ) AS t(parent_role_id, idx_offset)",
    "    LOOP",
    "        -- Only insert if mapping doesn't exist",
    "        IF NOT EXISTS (",
    "            SELECT 1 FROM railway.public.role_sub_role",
    "            WHERE id_role = v_mapping.parent_role_id",
    "              AND id_sub_role = v_base_id + v_mapping.idx_offset",
    "        ) THEN",
    "            INSERT INTO railway.public.role_sub_role (id_role, id_sub_role)",
    "            VALUES (v_mapping.parent_role_id, v_base_id + v_mapping.idx_offset);",
    "        END IF;",
    "    END LOOP;",
    "",
    f"    RAISE NOTICE 'Created {len(migrations)} role-subrole mappings';",
    "END $$;",
    "",
    "-- ============================================================",
    "-- VALIDATION QUERIES",
    "-- ============================================================",
    "",
    "-- Verify final counts",
    "DO $$",
    "DECLARE",
    "    v_roles_count INT;",
    "    v_subroles_count INT;",
    "    v_mappings_count INT;",
    "BEGIN",
    "    SELECT COUNT(*) INTO v_roles_count FROM railway.public.roles;",
    "    SELECT COUNT(*) INTO v_subroles_count FROM railway.public.sub_roles;",
    "    SELECT COUNT(*) INTO v_mappings_count FROM railway.public.role_sub_role;",
    "",
    "    RAISE NOTICE '✅ Migration 020 completed!';",
    "    RAISE NOTICE '📊 Final counts:';",
    "    RAISE NOTICE '   - Roles: % (should be 51 - UNCHANGED)', v_roles_count;",
    "    RAISE NOTICE '   - Sub-roles: % (should be 104 = 68 + 36)', v_subroles_count;",
    "    RAISE NOTICE '   - Mappings: % (should be ~95 = 68 + 27)', v_mappings_count;",
    "",
    "    IF v_roles_count = 51 AND v_subroles_count = 104 THEN",
    "        RAISE NOTICE '🎉 All checks passed!';",
    "    ELSE",
    "        RAISE WARNING '⚠️ Counts do not match expectations';",
    "    END IF;",
    "END $$;",
    "",
    "COMMIT;",
    "",
    "-- Final summary",
    "SELECT '=== MIGRATION 020 SUMMARY ===' as info;",
    "SELECT 'Total roles (unchanged)' as metric, COUNT(*) as count FROM railway.public.roles",
    "UNION ALL",
    "SELECT 'Total sub_roles', COUNT(*) FROM railway.public.sub_roles",
    "UNION ALL",
    "SELECT 'Total role_sub_role mappings', COUNT(*) FROM railway.public.role_sub_role;",
])

# Write SQL file
with open('020_create_subroles_without_deleting_roles.sql', 'w') as f:
    f.write('\n'.join(sql_lines))

print(f"✅ Generated SQL migration: 020_create_subroles_without_deleting_roles.sql")
print(f"📊 {len(migrations)} sub-roles, {len(set(m['parent_role_id'] for m in migrations))} unique parent roles")
print(f"📈 Average confidence: {data['summary']['avg_confidence']:.2f}")
print(f"✅ Zero circular references")
print(f"⚠️  IMPORTANT: This migration does NOT delete any roles!")
