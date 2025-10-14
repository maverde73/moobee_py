-- Migration 016 ROLLBACK: AI-Powered Roles to Sub-Roles (FIXED)
-- Generated: 2025-10-03 01:08:00

BEGIN;

-- Step 1: Delete role-subrole mappings created by this migration
DELETE FROM railway.public.role_sub_role
WHERE id_sub_role IN (
    SELECT id FROM railway.public.sub_roles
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
    )
);

-- Step 2: Delete new sub-roles created by this migration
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

-- Step 3: Verification
DO $$
DECLARE
    v_subroles_count INT;
    v_mappings_count INT;
BEGIN
    SELECT COUNT(*) INTO v_subroles_count
    FROM railway.public.sub_roles
    WHERE "Sub_Role" IN (
        'bioinformatics scientists',
        'blockchain engineers',
        'data scientists',
        'web developers',
        'penetration testers'
    );

    IF v_subroles_count = 0 THEN
        RAISE NOTICE '✅ Rollback successful - All migrated sub-roles removed';
    ELSE
        RAISE WARNING '❌ Rollback incomplete - Found % sub-roles still present', v_subroles_count;
    END IF;
END $$;

COMMIT;
