-- Migration 016: Migrate misclassified roles to sub_roles
-- Generated: 2025-10-02 22:56:19
-- AI Model: gpt-4o (OpenAI)
-- Total roles migrated: 12
-- Average confidence: 1.00

-- ============================================================
-- BACKUP EXISTING DATA
-- ============================================================

-- Create backup of roles table
CREATE TABLE IF NOT EXISTS railway.public.roles_backup_016 AS
SELECT * FROM railway.public.roles
WHERE id IN (1, 2, 3, 4, 5, 30, 32, 33, 44, 45, 46, 51);

-- Create backup of role_sub_role table (if any mappings exist)
CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016 AS
SELECT * FROM railway.public.role_sub_role
WHERE id_role IN (1, 2, 3, 4, 5, 30, 32, 33, 44, 45, 46, 51);

-- ============================================================
-- INSERT NEW SUB-ROLES
-- ============================================================

DO $$
DECLARE
    v_next_id INT;
BEGIN
    -- Get next available sub_role ID
    SELECT COALESCE(MAX(id), 0) + 1 INTO v_next_id FROM railway.public.sub_roles;

    -- Insert all new sub-roles
    INSERT INTO railway.public.sub_roles (id, "Sub_Role", "NameKnown_Sub_Role", "Synonyms_Sub_Role")
    VALUES
        (v_next_id, 'network and computer systems administrators', 'Network and Computer Systems Administrator',
         ARRAY['System Administrator', 'Network Administrator', 'SysAdmin', 'Network Manager', 'IT Administrator']),

        (v_next_id + 1, 'radio frequency identification device specialists', 'RFID Specialist',
         ARRAY['RFID Expert', 'RFID Technician', 'Radio Frequency Identification Specialist', 'RFID Professional', 'RFID Consultant']),

        (v_next_id + 2, 'geographic information systems technologists and technicians', 'GIS Technologist',
         ARRAY['GIS Specialist', 'Geospatial Technologist', 'Geographic Information Systems Technologist', 'GIS Technician', 'GIS Analyst']),

        (v_next_id + 3, 'remote sensing scientists and technologists', 'Remote Sensing Scientist',
         ARRAY['Remote Sensing Engineers', 'GIS Remote Sensing Specialist', 'Geospatial Scientist', 'Remote Sensing Expert', 'Satellite Data Analyst']),

        (v_next_id + 4, 'robotics engineers', 'Robotics Engineer',
         ARRAY['Robotics Engineer', 'Robotics Designer', 'Automation Engineer', 'Robot Programmer', 'Roboticist']),

        (v_next_id + 5, 'statisticians', 'Statistician',
         ARRAY['Statistician', 'Statisticians', 'Stats Analyst', 'Data Analyst', 'Quantitative Analyst']),

        (v_next_id + 6, 'web developers', 'Web Developer',
         ARRAY['Web Developers', 'Frontend Developer', 'Backend Developer', 'Web Engineer', 'Web Programmer']),

        (v_next_id + 7, 'quality control analysts', 'Quality Control Analyst',
         ARRAY['QC Analyst', 'Quality Analyst', 'Quality Assurance Analyst', 'QA Analyst', 'Quality Inspector']),

        (v_next_id + 8, 'software developers', 'Software Developer',
         ARRAY['Software Engineer', 'Programmer', 'Coder', 'Application Developer', 'Software Programmer']),

        (v_next_id + 9, 'robotics technicians', 'Robotics Technician',
         ARRAY['Robotics Tech', 'Automation Technician', 'Robotic Systems Technician', 'Robotics Maintenance Technician', 'Robot Technician']),

        (v_next_id + 10, 'information security engineers', 'Information Security Engineer',
         ARRAY['Cybersecurity Engineer', 'Security Engineer', 'InfoSec Engineer', 'Network Security Engineer', 'IT Security Engineer']),

        (v_next_id + 11, 'models', 'Professional Model',
         ARRAY['Model', 'Fashion Model', 'Runway Model', 'Commercial Model', 'Editorial Model']);

    RAISE NOTICE 'Inserted 12 new sub-roles starting from ID %', v_next_id;
END $$;

-- ============================================================
-- CREATE ROLE-SUBROLE MAPPINGS
-- ============================================================

DO $$
DECLARE
    v_next_id INT;
BEGIN
    SELECT COALESCE(MAX(id), 0) + 1 INTO v_next_id FROM railway.public.sub_roles;

    -- Map each new sub-role to its parent role
    INSERT INTO railway.public.role_sub_role (id_role, id_sub_role)
    SELECT parent_role_id, sub_role_id
    FROM (VALUES
        (1, v_next_id),      -- network and computer systems administrator
        (2, v_next_id + 1),  -- rfid specialist
        (3, v_next_id + 2),  -- gis technologist
        (4, v_next_id + 3),  -- remote sensing scientist
        (5, v_next_id + 4),  -- robotics engineers
        (30, v_next_id + 5), -- statistician
        (32, v_next_id + 6), -- web developer
        (33, v_next_id + 7), -- quality control analyst
        (44, v_next_id + 8), -- software developer
        (45, v_next_id + 9), -- robotics technician
        (46, v_next_id + 10),-- information security engineer
        (51, v_next_id + 11) -- model
    ) AS mappings(parent_role_id, sub_role_id)
    ON CONFLICT (id_role, id_sub_role) DO NOTHING;

    RAISE NOTICE 'Created 12 role-subrole mappings';
END $$;

-- ============================================================
-- UPDATE EMPLOYEE REFERENCES (if needed)
-- ============================================================

-- Check if any employees are using these old role IDs
DO $$
DECLARE
    v_employee_count INT;
BEGIN
    SELECT COUNT(*) INTO v_employee_count
    FROM railway.public.employee_roles
    WHERE role_id IN (1, 2, 3, 4, 5, 30, 32, 33, 44, 45, 46, 51)
      AND sub_role_id IS NULL;

    IF v_employee_count > 0 THEN
        RAISE NOTICE 'Found % employees with old role assignments (no sub_role)', v_employee_count;
        RAISE NOTICE 'Manual review recommended before deleting old roles';
    ELSE
        RAISE NOTICE 'No employee assignments found for old roles';
    END IF;
END $$;

-- ============================================================
-- SOFT DELETE OLD ROLES (commented out for safety)
-- ============================================================

-- IMPORTANT: Only run this after verifying all employees have been updated
-- UPDATE railway.public.roles
-- SET is_active = false
-- WHERE id IN (1, 2, 3, 4, 5, 30, 32, 33, 44, 45, 46, 51);

-- ============================================================
-- VALIDATION QUERIES
-- ============================================================

-- Verify new sub-roles were created
SELECT 'New sub-roles count' as check_type, COUNT(*) as result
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

-- Verify role-subrole mappings
SELECT 'Role-subrole mappings count' as check_type, COUNT(*) as result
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

-- Show new sub-roles with parent roles
SELECT
    r.id as parent_role_id,
    r."Role" as parent_role_name,
    sr.id as sub_role_id,
    sr."Sub_Role" as sub_role_name,
    sr."NameKnown_Sub_Role" as display_name,
    array_length(sr."Synonyms_Sub_Role", 1) as synonym_count
FROM railway.public.role_sub_role rsr
JOIN railway.public.roles r ON rsr.id_role = r.id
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
)
ORDER BY r.id;

-- ============================================================
-- ROLLBACK SCRIPT (save separately as 016_rollback.sql)
-- ============================================================
/*
-- Restore from backup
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

-- Delete role-subrole mappings
DELETE FROM railway.public.role_sub_role
WHERE id_sub_role IN (
    SELECT id FROM railway.public.sub_roles
    WHERE "Sub_Role" IN (...)
);

-- Restore roles from backup
INSERT INTO railway.public.roles
SELECT * FROM railway.public.roles_backup_016
ON CONFLICT (id) DO UPDATE SET is_active = EXCLUDED.is_active;

-- Restore role_sub_role from backup
INSERT INTO railway.public.role_sub_role
SELECT * FROM railway.public.role_sub_role_backup_016
ON CONFLICT (id_role, id_sub_role) DO NOTHING;

-- Drop backup tables
DROP TABLE IF EXISTS railway.public.roles_backup_016;
DROP TABLE IF EXISTS railway.public.role_sub_role_backup_016;
*/
