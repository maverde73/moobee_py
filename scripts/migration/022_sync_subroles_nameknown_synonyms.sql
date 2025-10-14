-- Migration 022: Sync NameKnown_Sub_Role and Synonyms_Sub_Role from skills_roles_db schema
-- Generated: 2025-10-03 03:00:00
-- Purpose: Copy missing NameKnown and Synonyms data from source schema to public schema
-- Depends on: 020_create_subroles_without_deleting_roles.sql, 021_delete_migrated_roles_final.sql

BEGIN;

-- ============================================================
-- BACKUP BEFORE UPDATE
-- ============================================================

-- Backup current state of sub_roles
DROP TABLE IF EXISTS railway.public.sub_roles_backup_022;
CREATE TABLE railway.public.sub_roles_backup_022 AS
SELECT * FROM railway.public.sub_roles;

-- ============================================================
-- VERIFICATION - Check match counts
-- ============================================================

DO $$
DECLARE
    v_public_total INT;
    v_public_with_data INT;
    v_source_total INT;
    v_matching_records INT;
BEGIN
    -- Count records in public schema
    SELECT COUNT(*) INTO v_public_total FROM railway.public.sub_roles;
    SELECT COUNT(*) INTO v_public_with_data
    FROM railway.public.sub_roles
    WHERE "NameKnown_Sub_Role" IS NOT NULL AND "NameKnown_Sub_Role" != '';

    -- Count records in source schema
    SELECT COUNT(*) INTO v_source_total FROM railway.skills_roles_db.sub_roles;

    -- Count matching records
    SELECT COUNT(*) INTO v_matching_records
    FROM railway.public.sub_roles p
    JOIN railway.skills_roles_db.sub_roles s
      ON LOWER(p."Sub_Role") = LOWER(s."Sub_Role");

    RAISE NOTICE '📊 Pre-update statistics:';
    RAISE NOTICE '   - Public sub_roles total: %', v_public_total;
    RAISE NOTICE '   - Public with NameKnown: %', v_public_with_data;
    RAISE NOTICE '   - Source sub_roles total: %', v_source_total;
    RAISE NOTICE '   - Matching records: %', v_matching_records;
    RAISE NOTICE '   - Records to update: %', v_matching_records - v_public_with_data;
END $$;

-- ============================================================
-- UPDATE OPERATION
-- ============================================================

-- Update NameKnown_Sub_Role and Synonyms_Sub_Role from source schema
UPDATE railway.public.sub_roles p
SET
    "NameKnown_Sub_Role" = s."NameKnown_Sub_Role",
    "Synonyms_Sub_Role" = s."Synonyms_Sub_Role"
FROM railway.skills_roles_db.sub_roles s
WHERE LOWER(p."Sub_Role") = LOWER(s."Sub_Role")
  AND (
    p."NameKnown_Sub_Role" IS NULL
    OR p."NameKnown_Sub_Role" = ''
    OR p."Synonyms_Sub_Role" IS NULL
    OR array_length(p."Synonyms_Sub_Role", 1) IS NULL
  );

-- ============================================================
-- POST-UPDATE VERIFICATION
-- ============================================================

DO $$
DECLARE
    v_public_total INT;
    v_public_with_nameknown INT;
    v_public_with_synonyms INT;
    v_records_updated INT;
BEGIN
    -- Count updated records
    SELECT COUNT(*) INTO v_public_total FROM railway.public.sub_roles;

    SELECT COUNT(*) INTO v_public_with_nameknown
    FROM railway.public.sub_roles
    WHERE "NameKnown_Sub_Role" IS NOT NULL AND "NameKnown_Sub_Role" != '';

    SELECT COUNT(*) INTO v_public_with_synonyms
    FROM railway.public.sub_roles
    WHERE "Synonyms_Sub_Role" IS NOT NULL
      AND array_length("Synonyms_Sub_Role", 1) > 0;

    -- Calculate updated records
    SELECT COUNT(*) INTO v_records_updated
    FROM railway.public.sub_roles p
    JOIN railway.public.sub_roles_backup_022 b ON p.id = b.id
    WHERE (b."NameKnown_Sub_Role" IS NULL OR b."NameKnown_Sub_Role" = '')
      AND p."NameKnown_Sub_Role" IS NOT NULL;

    RAISE NOTICE '';
    RAISE NOTICE '✅ Migration 022 completed!';
    RAISE NOTICE '📊 Post-update statistics:';
    RAISE NOTICE '   - Total sub_roles: %', v_public_total;
    RAISE NOTICE '   - With NameKnown: % (expected: 104)', v_public_with_nameknown;
    RAISE NOTICE '   - With Synonyms: % (expected: 104)', v_public_with_synonyms;
    RAISE NOTICE '   - Records updated: %', v_records_updated;

    IF v_public_with_nameknown = 104 AND v_public_with_synonyms = 104 THEN
        RAISE NOTICE '🎉 All checks passed! All sub-roles now have NameKnown and Synonyms';
    ELSE
        RAISE WARNING '⚠️ Some sub-roles may still be missing data';
    END IF;
END $$;

COMMIT;

-- ============================================================
-- FINAL SUMMARY QUERIES
-- ============================================================

SELECT '=== MIGRATION 022 SUMMARY ===' as info;

-- Show total counts
SELECT 'Total sub_roles' as metric, COUNT(*) as count
FROM railway.public.sub_roles
UNION ALL
SELECT 'With NameKnown_Sub_Role', COUNT(*)
FROM railway.public.sub_roles
WHERE "NameKnown_Sub_Role" IS NOT NULL AND "NameKnown_Sub_Role" != ''
UNION ALL
SELECT 'With Synonyms_Sub_Role', COUNT(*)
FROM railway.public.sub_roles
WHERE "Synonyms_Sub_Role" IS NOT NULL AND array_length("Synonyms_Sub_Role", 1) > 0;

-- Show sample of updated records
SELECT '=== SAMPLE UPDATED RECORDS ===' as info;

SELECT p.id, p."Sub_Role", p."NameKnown_Sub_Role",
       array_length(p."Synonyms_Sub_Role", 1) as synonyms_count
FROM railway.public.sub_roles p
WHERE p."NameKnown_Sub_Role" IS NOT NULL
ORDER BY p.id
LIMIT 10;

-- Verify no data loss on records that already had data (36 from migration 020)
SELECT '=== VERIFY MIGRATION 020 DATA PRESERVED ===' as info;

SELECT COUNT(*) as migration_020_records_preserved
FROM railway.public.sub_roles p
JOIN railway.public.sub_roles_backup_022 b ON p.id = b.id
WHERE b."NameKnown_Sub_Role" IS NOT NULL
  AND p."NameKnown_Sub_Role" = b."NameKnown_Sub_Role"
  AND p."Synonyms_Sub_Role" = b."Synonyms_Sub_Role";
