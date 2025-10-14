-- Migration 018: Restore 36 deleted roles (they can be both roles AND sub-roles)
-- Generated: 2025-10-03 01:35:00
-- Rollback: Migration 017 deleted roles that should remain as both parent roles and sub-roles

BEGIN;

-- Restore 36 roles from backup
INSERT INTO railway.public.roles
SELECT * FROM railway.public.roles_deleted_017
ON CONFLICT (id) DO NOTHING;

-- Restore role_soft_skills from backup
INSERT INTO railway.public.role_soft_skills
SELECT * FROM railway.public.role_soft_skills_deleted_017
ON CONFLICT (id) DO NOTHING;

-- Verify restoration
DO $$
DECLARE
    v_roles_count INT;
    v_soft_skills_count INT;
BEGIN
    SELECT COUNT(*) INTO v_roles_count FROM railway.public.roles;

    SELECT COUNT(*) INTO v_soft_skills_count
    FROM railway.public.role_soft_skills rss
    JOIN railway.public.roles_deleted_017 rd ON rss."roleId" = rd.id;

    RAISE NOTICE '✅ Restored roles count: %', v_roles_count;
    RAISE NOTICE '✅ Restored role_soft_skills: %', v_soft_skills_count;
    RAISE NOTICE '📊 Expected: 51 roles total (15 + 36 restored)';

    IF v_roles_count = 51 THEN
        RAISE NOTICE '🎉 Successfully restored all 36 roles!';
    ELSE
        RAISE WARNING '⚠️ Unexpected role count: %, expected 51', v_roles_count;
    END IF;
END $$;

COMMIT;

-- Final verification
SELECT '=== FINAL STATUS ===' as info;

SELECT 'Total roles' as metric, COUNT(*) as count
FROM railway.public.roles
UNION ALL
SELECT 'Total sub_roles', COUNT(*)
FROM railway.public.sub_roles
UNION ALL
SELECT 'Total role_sub_role mappings', COUNT(*)
FROM railway.public.role_sub_role
UNION ALL
SELECT 'Software Developers sub-roles', COUNT(*)
FROM railway.public.role_sub_role
WHERE id_role = 44;
