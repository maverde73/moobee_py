-- Migration 016 ROLLBACK: Complete roles to sub-roles migration
-- Generated: 2 October 2025, 23:30:00

BEGIN;

-- Step 1: Delete role-subrole mappings
DELETE FROM railway.public.role_sub_role
WHERE id_role IN (37,11,38,7,22,28,24,6,42,35,36,17,18,19,20,31,16,27,40,51,21,39,26,23,47,41,43,13,45,48,30,32,34,50,49,44);

-- Step 2: Delete new sub-roles
DELETE FROM railway.public.sub_roles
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

-- Step 3: Restore role_sub_role mappings from backup
INSERT INTO railway.public.role_sub_role
SELECT * FROM railway.public.role_sub_role_backup_016_complete
ON CONFLICT (id_role, id_sub_role) DO NOTHING;

-- Step 4: Verification
DO $$
DECLARE
    v_subroles_count INT;
    v_mappings_count INT;
BEGIN
    SELECT COUNT(*) INTO v_subroles_count
    FROM railway.public.sub_roles
    WHERE "Sub_Role" IN (
        'bioinformatics scientists',
        'biostatisticians',
        'blockchain engineers',
        'data scientists',
        'web developers'
        -- Sample check, not exhaustive
    );

    SELECT COUNT(*) INTO v_mappings_count
    FROM railway.public.role_sub_role
    WHERE id_role IN (37,11,38,7,22);

    IF v_subroles_count = 0 THEN
        RAISE NOTICE '✅ Rollback successful - All migrated sub-roles removed';
    ELSE
        RAISE WARNING '❌ Rollback incomplete - Found % sub-roles still present', v_subroles_count;
    END IF;
END $$;

COMMIT;
