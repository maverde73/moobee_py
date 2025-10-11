-- Migration 017: Delete 36 roles that were migrated to sub-roles
-- Generated: 2025-10-03 01:30:00
-- Depends on: 016_migrate_roles_fixed_v3.sql

BEGIN;

-- Backup roles before deletion
CREATE TABLE IF NOT EXISTS railway.public.roles_deleted_017 AS
SELECT * FROM railway.public.roles
WHERE id IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

-- Verify no dependencies exist
DO $$
DECLARE
    v_employee_roles_count INT;
    v_role_sub_role_count INT;
BEGIN
    SELECT COUNT(*) INTO v_employee_roles_count
    FROM railway.public.employee_roles
    WHERE role_id IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

    SELECT COUNT(*) INTO v_role_sub_role_count
    FROM railway.public.role_sub_role
    WHERE id_role IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

    IF v_employee_roles_count > 0 THEN
        RAISE EXCEPTION '❌ Cannot delete: % employee_roles still reference these roles', v_employee_roles_count;
    END IF;

    IF v_role_sub_role_count > 0 THEN
        RAISE EXCEPTION '❌ Cannot delete: % role_sub_role still reference these roles', v_role_sub_role_count;
    END IF;

    RAISE NOTICE '✅ No dependencies found, safe to delete';
END $$;

-- Backup role_soft_skills before deletion
CREATE TABLE IF NOT EXISTS railway.public.role_soft_skills_deleted_017 AS
SELECT * FROM railway.public.role_soft_skills
WHERE "roleId" IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

-- Delete role_soft_skills first (foreign key dependency)
DELETE FROM railway.public.role_soft_skills
WHERE "roleId" IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

-- Delete the 36 roles
DELETE FROM railway.public.roles
WHERE id IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

-- Verify deletion
DO $$
DECLARE
    v_roles_count INT;
    v_deleted_count INT;
    v_soft_skills_deleted INT;
BEGIN
    SELECT COUNT(*) INTO v_roles_count FROM railway.public.roles;
    SELECT COUNT(*) INTO v_deleted_count FROM railway.public.roles_deleted_017;
    SELECT COUNT(*) INTO v_soft_skills_deleted FROM railway.public.role_soft_skills_deleted_017;

    RAISE NOTICE '✅ Successfully deleted % roles', v_deleted_count;
    RAISE NOTICE '✅ Successfully deleted % role_soft_skills records', v_soft_skills_deleted;
    RAISE NOTICE '📊 Remaining roles: %', v_roles_count;
    RAISE NOTICE '📊 Expected: 15 roles (51 - 36 = 15)';

    IF v_deleted_count = 36 AND v_roles_count = 15 THEN
        RAISE NOTICE '🎉 Migration 017 completed successfully!';
    ELSE
        RAISE WARNING '⚠️ Unexpected counts - please verify';
    END IF;
END $$;

COMMIT;

-- Final verification
SELECT '=== FINAL COUNTS ===' as info;
SELECT 'roles' as table_name, COUNT(*) as count FROM railway.public.roles
UNION ALL
SELECT 'sub_roles', COUNT(*) FROM railway.public.sub_roles
UNION ALL
SELECT 'role_sub_role', COUNT(*) FROM railway.public.role_sub_role;
