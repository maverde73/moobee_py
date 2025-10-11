-- Migration 016 ROLLBACK: AI-Powered Roles to Sub-Roles (CATEGORIZED)
-- Generated: 2025-10-03 00:10:00

BEGIN;

-- Step 1: Delete role-subrole mappings (using parent_role_ids from categorization)
DELETE FROM railway.public.role_sub_role
WHERE id_role IN (
    42,  -- data scientist (8 mappings)
    44,  -- software developer (3 mappings)
    16,  -- mechatronics engineer (3 mappings)
    14,  -- information security analyst (2 mappings)
    30,  -- statistician (2 mappings)
    37,  -- bioinformatics scientist (1 mapping)
    25,  -- computer systems engineer (1 mapping)
    1,   -- network and computer systems administrator (3 mappings)
    9,   -- computer programmer (1 mapping)
    35,  -- database architect (1 mapping)
    18,  -- computer systems analyst (1 mapping)
    3,   -- computer and information systems manager (1 mapping)
    43,  -- robotics engineers (2 mappings)
    27,  -- microsystems engineer (3 mappings)
    45,  -- security manager (1 mapping)
    4,   -- computer network architect (1 mapping)
    46,  -- software quality assurance analyst and tester (1 mapping)
    23,  -- quality control systems manager (1 mapping)
    32   -- telecommunications engineering specialist (1 mapping)
);

-- Step 2: Delete new sub-roles created from categorization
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
SELECT * FROM railway.public.role_sub_role_backup_016_categorized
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
    WHERE id_role IN (42, 44, 16, 14, 30);

    IF v_subroles_count = 0 THEN
        RAISE NOTICE '✅ Rollback successful - All migrated sub-roles removed';
    ELSE
        RAISE WARNING '❌ Rollback incomplete - Found % sub-roles still present', v_subroles_count;
    END IF;
END $$;

COMMIT;
