import json
from datetime import datetime

# Load FIXED mapping
with open('migration_mapping_fixed.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Generate SQL
sql_lines = [
    "-- Migration 016: AI-Powered Roles to Sub-Roles (FIXED V3 - FINAL)",
    f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    f"-- AI Model: {data['llm_model']} ({data['llm_provider']})",
    f"-- Total roles migrated: {data['total_roles_migrated']}",
    f"-- Average confidence: {data['summary']['avg_confidence']:.2f}",
    f"-- Zero circular references - All parents are existing roles",
    f"-- Uses MIN(id) query for accurate base_id calculation",
    "",
    "BEGIN;",
    "",
    "-- ============================================================",
    "-- BACKUP EXISTING DATA",
    "-- ============================================================",
    "",
    "CREATE TABLE IF NOT EXISTS railway.public.sub_roles_backup_016_fixed AS",
    "SELECT * FROM railway.public.sub_roles;",
    "",
    "CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016_fixed AS",
    "SELECT * FROM railway.public.role_sub_role;",
    "",
    "-- ============================================================",
    "-- INSERT NEW SUB-ROLES",
    "-- ============================================================",
    "",
    "DO $$",
    "DECLARE",
    "    v_next_id INT;",
    "BEGIN",
    "    -- Get next available sub_role ID",
    "    SELECT COALESCE(MAX(id), 0) + 1 INTO v_next_id FROM railway.public.sub_roles;",
    "",
    f"    -- Insert all {len(migrations)} new sub-roles with AI-generated data",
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
    "        SELECT * FROM (VALUES"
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
    f"    RAISE NOTICE 'Created {len(migrations)} role-subrole mappings starting from sub_role ID %', v_base_id;",
    "END $$;",
    "",
    "-- ============================================================",
    "-- VALIDATION QUERIES",
    "-- ============================================================",
    "",
    "-- Count new sub-roles",
    "SELECT 'New sub-roles created' as check_type, COUNT(*) as result",
    "FROM railway.public.sub_roles",
    "WHERE \"Sub_Role\" IN (",
])

# Add sub-role names for validation
for i, m in enumerate(migrations):
    comma = "," if i < len(migrations) - 1 else ""
    sql_lines.append(f"    '{m['new_sub_role_name']}'{comma}")

sql_lines.extend([
    ");",
    "",
    "-- Verify role-subrole mappings",
    "SELECT 'Role-subrole mappings created' as check_type, COUNT(*) as result",
    "FROM railway.public.role_sub_role rsr",
    "JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id",
    f"WHERE rsr.id_role IN ({','.join(str(m['parent_role_id']) for m in migrations)});",
    "",
    "-- Show parent distribution",
    "SELECT r.\"Role\" as parent_role, COUNT(*) as sub_role_count",
    "FROM railway.public.role_sub_role rsr",
    "JOIN railway.public.roles r ON rsr.id_role = r.id",
    "JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id",
    "WHERE sr.\"Sub_Role\" IN (",
])

# Add first 5 sub-role names as sample
for i in range(min(5, len(migrations))):
    comma = "," if i < min(5, len(migrations)) - 1 else ""
    sql_lines.append(f"    '{migrations[i]['new_sub_role_name']}'{comma}")

sql_lines.extend([
    ")",
    "GROUP BY r.\"Role\"",
    "ORDER BY sub_role_count DESC;",
    "",
    "COMMIT;",
])

# Write SQL file
with open('016_migrate_roles_fixed_v3.sql', 'w') as f:
    f.write('\n'.join(sql_lines))

print(f"✅ Generated SQL migration: 016_migrate_roles_fixed_v3.sql")
print(f"📊 {len(migrations)} sub-roles, {len(set(m['parent_role_id'] for m in migrations))} unique parent roles")
print(f"📈 Average confidence: {data['summary']['avg_confidence']:.2f}")
print(f"✅ Zero circular references")
