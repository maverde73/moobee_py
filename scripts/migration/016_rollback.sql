-- Migration 016 ROLLBACK: Revert roles to sub-roles migration
-- Generated: 2025-10-02 22:56:19

-- ============================================================
-- ROLLBACK PROCEDURE
-- ============================================================

BEGIN;

-- Step 1: Delete role-subrole mappings for migrated roles
DELETE FROM railway.public.role_sub_role
WHERE id_sub_role IN (
    SELECT id FROM railway.public.sub_roles
    WHERE "Sub_Role" IN (
        'network and computer systems administrators',
        'radio frequency identification device specialists',
        'geographic information systems technologists and technicians',
        'remote sensing scientists and technologists',
        'robotics engineers',
        'statisticians',
        'web developers',
        'quality control analysts',
        'software developers',
        'robotics technicians',
        'information security engineers',
        'models'
    )
);

-- Step 2: Delete new sub-roles
DELETE FROM railway.public.sub_roles
WHERE "Sub_Role" IN (
    'network and computer systems administrators',
    'radio frequency identification device specialists',
    'geographic information systems technologists and technicians',
    'remote sensing scientists and technologists',
    'robotics engineers',
    'statisticians',
    'web developers',
    'quality control analysts',
    'software developers',
    'robotics technicians',
    'information security engineers',
    'models'
);

-- Step 3: Restore roles from backup (if they were soft deleted)
UPDATE railway.public.roles
SET is_active = true
WHERE id IN (1, 2, 3, 4, 5, 30, 32, 33, 44, 45, 46, 51);

-- Step 4: Restore role_sub_role mappings from backup
INSERT INTO railway.public.role_sub_role
SELECT * FROM railway.public.role_sub_role_backup_016
ON CONFLICT (id_role, id_sub_role) DO NOTHING;

-- Step 5: Verify rollback
DO $$
DECLARE
    v_subroles_count INT;
    v_mappings_count INT;
BEGIN
    SELECT COUNT(*) INTO v_subroles_count
    FROM railway.public.sub_roles
    WHERE "Sub_Role" IN (
        'network and computer systems administrators',
        'radio frequency identification device specialists',
        'geographic information systems technologists and technicians',
        'remote sensing scientists and technologists',
        'robotics engineers',
        'statisticians',
        'web developers',
        'quality control analysts',
        'software developers',
        'robotics technicians',
        'information security engineers',
        'models'
    );

    SELECT COUNT(*) INTO v_mappings_count
    FROM railway.public.role_sub_role rsr
    JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id
    WHERE sr."Sub_Role" IN (
        'network and computer systems administrators',
        'radio frequency identification device specialists',
        'geographic information systems technologists and technicians',
        'remote sensing scientists and technologists',
        'robotics engineers',
        'statisticians',
        'web developers',
        'quality control analysts',
        'software developers',
        'robotics technicians',
        'information security engineers',
        'models'
    );

    IF v_subroles_count = 0 AND v_mappings_count = 0 THEN
        RAISE NOTICE '✅ Rollback successful - All migrated sub-roles removed';
    ELSE
        RAISE WARNING '❌ Rollback incomplete - Found % sub-roles and % mappings', v_subroles_count, v_mappings_count;
    END IF;
END $$;

-- Step 6: Drop backup tables (optional - comment out to keep backups)
-- DROP TABLE IF EXISTS railway.public.roles_backup_016;
-- DROP TABLE IF EXISTS railway.public.role_sub_role_backup_016;

COMMIT;
