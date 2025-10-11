-- Migration 019: Complete rollback to state before Migration 016
-- Generated: 2025-10-03 01:40:00
-- This restores the database to the exact state before Migration 016 was executed

BEGIN;

-- Step 1: Delete the 36 NEW sub-roles created by migration 016
DELETE FROM railway.public.sub_roles
WHERE id >= 69 AND "Sub_Role" IN (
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

-- Step 2: Verify final state
DO $$
DECLARE
    v_roles_count INT;
    v_subroles_count INT;
    v_mappings_count INT;
BEGIN
    SELECT COUNT(*) INTO v_roles_count FROM railway.public.roles;
    SELECT COUNT(*) INTO v_subroles_count FROM railway.public.sub_roles;
    SELECT COUNT(*) INTO v_mappings_count FROM railway.public.role_sub_role;

    RAISE NOTICE '✅ Complete rollback executed';
    RAISE NOTICE '📊 Final state:';
    RAISE NOTICE '   - Roles: % (expected: 51)', v_roles_count;
    RAISE NOTICE '   - Sub-roles: % (expected: 68)', v_subroles_count;
    RAISE NOTICE '   - Mappings: % (expected: 27 or similar to original)', v_mappings_count;

    IF v_roles_count = 51 AND v_subroles_count = 68 THEN
        RAISE NOTICE '🎉 Successfully rolled back to pre-migration 016 state!';
    ELSE
        RAISE WARNING '⚠️ State may not match expectations - please verify';
    END IF;
END $$;

COMMIT;

-- Final verification queries
SELECT '=== ROLLBACK STATUS ===' as info;

SELECT 'Total roles' as metric, COUNT(*) as count
FROM railway.public.roles
UNION ALL
SELECT 'Total sub_roles', COUNT(*)
FROM railway.public.sub_roles
UNION ALL
SELECT 'Total role_sub_role mappings', COUNT(*)
FROM railway.public.role_sub_role;

-- Verify no sub-roles from migration 016 remain
SELECT 'Migration 016 sub-roles remaining' as check_type, COUNT(*) as count
FROM railway.public.sub_roles
WHERE "Sub_Role" IN (
    'blockchain engineers', 'data scientists', 'web developers',
    'penetration testers', 'bioinformatics scientists'
);
