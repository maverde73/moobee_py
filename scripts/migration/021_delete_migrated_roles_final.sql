-- Migration 021: Delete 36 migrated roles (now they exist as sub-roles)
-- Generated: 2025-10-03 02:40:00
-- Depends on: 020_create_subroles_without_deleting_roles.sql
-- Safe to delete: Zero employee assignments verified

BEGIN;

-- ============================================================
-- BACKUP BEFORE DELETION (safety measure)
-- ============================================================

-- Backup roles before deletion
DROP TABLE IF EXISTS railway.public.roles_deleted_021;
CREATE TABLE railway.public.roles_deleted_021 AS
SELECT * FROM railway.public.roles
WHERE "Role" IN (
    'bioinformatics scientists',
    'bioinformatics technicians',
    'biostatisticians',
    'blockchain engineers',
    'business intelligence analysts',
    'computer hardware engineers',
    'computer network support specialists',
    'computer numerically controlled tool programmers',
    'data scientists',
    'data warehousing specialists',
    'database administrators',
    'digital forensics analysts',
    'fuel cell engineers',
    'geographic information systems technologists and technicians',
    'health informatics specialists',
    'information technology project managers',
    'mechatronics engineers',
    'microsystems engineers',
    'models',
    'nanosystems engineers',
    'operations research analysts',
    'penetration testers',
    'photonics engineers',
    'quality control analysts',
    'radio frequency identification device specialists',
    'remote sensing scientists and technologists',
    'robotics engineers',
    'robotics technicians',
    'security management specialists',
    'statistical assistants',
    'statisticians',
    'telecommunications engineering specialists',
    'validation engineers',
    'video game designers',
    'web administrators',
    'web developers'
);

-- Backup role_soft_skills before CASCADE deletion
DROP TABLE IF EXISTS railway.public.role_soft_skills_deleted_021;
CREATE TABLE railway.public.role_soft_skills_deleted_021 AS
SELECT rss.*
FROM railway.public.role_soft_skills rss
JOIN railway.public.roles r ON rss."roleId" = r.id
WHERE r."Role" IN (
    'bioinformatics scientists',
    'bioinformatics technicians',
    'biostatisticians',
    'blockchain engineers',
    'business intelligence analysts',
    'computer hardware engineers',
    'computer network support specialists',
    'computer numerically controlled tool programmers',
    'data scientists',
    'data warehousing specialists',
    'database administrators',
    'digital forensics analysts',
    'fuel cell engineers',
    'geographic information systems technologists and technicians',
    'health informatics specialists',
    'information technology project managers',
    'mechatronics engineers',
    'microsystems engineers',
    'models',
    'nanosystems engineers',
    'operations research analysts',
    'penetration testers',
    'photonics engineers',
    'quality control analysts',
    'radio frequency identification device specialists',
    'remote sensing scientists and technologists',
    'robotics engineers',
    'robotics technicians',
    'security management specialists',
    'statistical assistants',
    'statisticians',
    'telecommunications engineering specialists',
    'validation engineers',
    'video game designers',
    'web administrators',
    'web developers'
);

-- ============================================================
-- SAFETY CHECKS
-- ============================================================

DO $$
DECLARE
    v_employee_roles_count INT;
    v_roles_to_delete INT;
    v_soft_skills_to_delete INT;
BEGIN
    -- Verify no employee assignments exist
    SELECT COUNT(*) INTO v_employee_roles_count
    FROM railway.public.employee_roles er
    JOIN railway.public.roles r ON er.role_id = r.id
    WHERE r."Role" IN (
        'bioinformatics scientists',
        'bioinformatics technicians',
        'biostatisticians',
        'blockchain engineers',
        'business intelligence analysts',
        'computer hardware engineers',
        'computer network support specialists',
        'computer numerically controlled tool programmers',
        'data scientists',
        'data warehousing specialists',
        'database administrators',
        'digital forensics analysts',
        'fuel cell engineers',
        'geographic information systems technologists and technicians',
        'health informatics specialists',
        'information technology project managers',
        'mechatronics engineers',
        'microsystems engineers',
        'models',
        'nanosystems engineers',
        'operations research analysts',
        'penetration testers',
        'photonics engineers',
        'quality control analysts',
        'radio frequency identification device specialists',
        'remote sensing scientists and technologists',
        'robotics engineers',
        'robotics technicians',
        'security management specialists',
        'statistical assistants',
        'statisticians',
        'telecommunications engineering specialists',
        'validation engineers',
        'video game designers',
        'web administrators',
        'web developers'
    );

    IF v_employee_roles_count > 0 THEN
        RAISE EXCEPTION '❌ ABORT: % employee_roles still reference these roles', v_employee_roles_count;
    END IF;

    -- Count what will be deleted
    SELECT COUNT(*) INTO v_roles_to_delete FROM railway.public.roles_deleted_021;
    SELECT COUNT(*) INTO v_soft_skills_to_delete FROM railway.public.role_soft_skills_deleted_021;

    RAISE NOTICE '✅ Safety check passed - zero employee assignments';
    RAISE NOTICE '📊 Will delete: % roles, % soft skills', v_roles_to_delete, v_soft_skills_to_delete;
END $$;

-- ============================================================
-- DELETE OPERATIONS
-- ============================================================

-- Delete role_soft_skills first (child table)
DELETE FROM railway.public.role_soft_skills
WHERE "roleId" IN (
    SELECT id FROM railway.public.roles
    WHERE "Role" IN (
        'bioinformatics scientists',
        'bioinformatics technicians',
        'biostatisticians',
        'blockchain engineers',
        'business intelligence analysts',
        'computer hardware engineers',
        'computer network support specialists',
        'computer numerically controlled tool programmers',
        'data scientists',
        'data warehousing specialists',
        'database administrators',
        'digital forensics analysts',
        'fuel cell engineers',
        'geographic information systems technologists and technicians',
        'health informatics specialists',
        'information technology project managers',
        'mechatronics engineers',
        'microsystems engineers',
        'models',
        'nanosystems engineers',
        'operations research analysts',
        'penetration testers',
        'photonics engineers',
        'quality control analysts',
        'radio frequency identification device specialists',
        'remote sensing scientists and technologists',
        'robotics engineers',
        'robotics technicians',
        'security management specialists',
        'statistical assistants',
        'statisticians',
        'telecommunications engineering specialists',
        'validation engineers',
        'video game designers',
        'web administrators',
        'web developers'
    )
);

-- Delete the 36 roles
DELETE FROM railway.public.roles
WHERE "Role" IN (
    'bioinformatics scientists',
    'bioinformatics technicians',
    'biostatisticians',
    'blockchain engineers',
    'business intelligence analysts',
    'computer hardware engineers',
    'computer network support specialists',
    'computer numerically controlled tool programmers',
    'data scientists',
    'data warehousing specialists',
    'database administrators',
    'digital forensics analysts',
    'fuel cell engineers',
    'geographic information systems technologists and technicians',
    'health informatics specialists',
    'information technology project managers',
    'mechatronics engineers',
    'microsystems engineers',
    'models',
    'nanosystems engineers',
    'operations research analysts',
    'penetration testers',
    'photonics engineers',
    'quality control analysts',
    'radio frequency identification device specialists',
    'remote sensing scientists and technologists',
    'robotics engineers',
    'robotics technicians',
    'security management specialists',
    'statistical assistants',
    'statisticians',
    'telecommunications engineering specialists',
    'validation engineers',
    'video game designers',
    'web administrators',
    'web developers'
);

-- ============================================================
-- VERIFICATION
-- ============================================================

DO $$
DECLARE
    v_roles_count INT;
    v_subroles_count INT;
    v_mappings_count INT;
    v_deleted_roles INT;
    v_deleted_soft_skills INT;
BEGIN
    SELECT COUNT(*) INTO v_roles_count FROM railway.public.roles;
    SELECT COUNT(*) INTO v_subroles_count FROM railway.public.sub_roles;
    SELECT COUNT(*) INTO v_mappings_count FROM railway.public.role_sub_role;
    SELECT COUNT(*) INTO v_deleted_roles FROM railway.public.roles_deleted_021;
    SELECT COUNT(*) INTO v_deleted_soft_skills FROM railway.public.role_soft_skills_deleted_021;

    RAISE NOTICE '✅ Migration 021 completed!';
    RAISE NOTICE '📊 Final counts:';
    RAISE NOTICE '   - Roles: % (should be 15 = 51 - 36)', v_roles_count;
    RAISE NOTICE '   - Sub-roles: % (should be 104 - unchanged)', v_subroles_count;
    RAISE NOTICE '   - Mappings: % (should be 104 - unchanged)', v_mappings_count;
    RAISE NOTICE '';
    RAISE NOTICE '🗑️  Deleted:';
    RAISE NOTICE '   - Roles: %', v_deleted_roles;
    RAISE NOTICE '   - Soft skills: %', v_deleted_soft_skills;
    RAISE NOTICE '';
    RAISE NOTICE '💾 Backups created:';
    RAISE NOTICE '   - roles_deleted_021 (% records)', v_deleted_roles;
    RAISE NOTICE '   - role_soft_skills_deleted_021 (% records)', v_deleted_soft_skills;

    IF v_roles_count = 15 AND v_subroles_count = 104 THEN
        RAISE NOTICE '🎉 All checks passed!';
    ELSE
        RAISE WARNING '⚠️ Counts may not match expectations - please verify';
    END IF;
END $$;

COMMIT;

-- ============================================================
-- FINAL SUMMARY
-- ============================================================

SELECT '=== MIGRATION 021 SUMMARY ===' as info;

SELECT 'Total roles (after deletion)' as metric, COUNT(*) as count
FROM railway.public.roles
UNION ALL
SELECT 'Total sub_roles (unchanged)', COUNT(*)
FROM railway.public.sub_roles
UNION ALL
SELECT 'Total role_sub_role mappings (unchanged)', COUNT(*)
FROM railway.public.role_sub_role
UNION ALL
SELECT 'Deleted roles (backed up)', COUNT(*)
FROM railway.public.roles_deleted_021
UNION ALL
SELECT 'Deleted soft skills (backed up)', COUNT(*)
FROM railway.public.role_soft_skills_deleted_021;

-- Verify sub-roles still exist
SELECT 'Sub-roles from deleted roles still exist' as check_type, COUNT(*) as count
FROM railway.public.sub_roles
WHERE "Sub_Role" IN (
    'bioinformatics scientists',
    'bioinformatics technicians',
    'biostatisticians',
    'blockchain engineers',
    'business intelligence analysts',
    'computer hardware engineers',
    'computer network support specialists',
    'computer numerically controlled tool programmers',
    'data scientists',
    'data warehousing specialists',
    'database administrators',
    'digital forensics analysts',
    'fuel cell engineers',
    'geographic information systems technologists and technicians',
    'health informatics specialists',
    'information technology project managers',
    'mechatronics engineers',
    'microsystems engineers',
    'models',
    'nanosystems engineers',
    'operations research analysts',
    'penetration testers',
    'photonics engineers',
    'quality control analysts',
    'radio frequency identification device specialists',
    'remote sensing scientists and technologists',
    'robotics engineers',
    'robotics technicians',
    'security management specialists',
    'statistical assistants',
    'statisticians',
    'telecommunications engineering specialists',
    'validation engineers',
    'video game designers',
    'web administrators',
    'web developers'
);
