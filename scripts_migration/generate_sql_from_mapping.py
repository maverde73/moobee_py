import json
from datetime import datetime

# Load categorized mapping
with open('migration_mapping_categorized.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Generate SQL
sql_lines = [
    "-- Migration 016: AI-Powered Roles to Sub-Roles (CATEGORIZED)",
    f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    f"-- AI Model: {data['llm_model']} ({data['llm_provider']})",
    f"-- Total roles migrated: {data['total_roles_migrated']}",
    f"-- Average confidence: {data['summary']['avg_confidence']:.2f}",
    "",
    "-- ============================================================",
    "-- BACKUP EXISTING DATA",
    "-- ============================================================",
    "",
    "CREATE TABLE IF NOT EXISTS railway.public.roles_backup_016_categorized AS",
    "SELECT * FROM railway.public.roles",
    f"WHERE id IN ({','.join(str(m['old_role_id']) for m in migrations)});",
    "",
    "CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016_categorized AS",
    "SELECT * FROM railway.public.role_sub_role",
    f"WHERE id_role IN ({','.join(str(m['old_role_id']) for m in migrations)});",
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
    f"    -- Get the base ID where we started inserting sub-roles",
    f"    SELECT COALESCE(MAX(id), 0) - {len(migrations) - 1} INTO v_base_id FROM railway.public.sub_roles;",
    "",
    "    -- Create mapping array (parent_role_id, offset_from_base)",
    "    FOR v_mapping IN",
    "        SELECT * FROM (VALUES"
])

# Add role mappings
for i, m in enumerate(migrations):
    comma = "," if i < len(migrations) - 1 else ""
    sql_lines.append(f"            ({m['parent_role_id']}, {i})  -- {m['old_role_name']} → {m['parent_role_name']}{comma}")

sql_lines.extend([
    "        ) AS t(parent_role_id, offset)",
    "    LOOP",
    "        INSERT INTO railway.public.role_sub_role (id_role, id_sub_role)",
    "        VALUES (v_mapping.parent_role_id, v_base_id + v_mapping.offset)",
    "        ON CONFLICT (id_role, id_sub_role) DO NOTHING;",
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
    "-- Show detailed mapping with confidence scores",
    "SELECT",
    "    r.id as parent_role_id,",
    "    r.\"Role\" as parent_role_name,",
    "    sr.id as sub_role_id,",
    "    sr.\"Sub_Role\" as sub_role_name,",
    "    sr.\"NameKnown_Sub_Role\" as display_name,",
    "    array_length(sr.\"Synonyms_Sub_Role\", 1) as synonym_count",
    "FROM railway.public.role_sub_role rsr",
    "JOIN railway.public.roles r ON rsr.id_role = r.id",
    "JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id",
    f"WHERE r.id IN ({','.join(str(m['parent_role_id']) for m in migrations)})",
    "ORDER BY r.id;",
])

# Write SQL file
with open('016_migrate_roles_categorized.sql', 'w') as f:
    f.write('\n'.join(sql_lines))

print(f"✅ Generated SQL migration: 016_migrate_roles_categorized.sql")
print(f"📊 {len(migrations)} sub-roles, {len(set(m['parent_role_id'] for m in migrations))} unique parent roles")
