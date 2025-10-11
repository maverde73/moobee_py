-- Migration 016: AI-Powered Roles to Sub-Roles (FIXED V3 - FINAL)
-- Generated: 2025-10-03 01:26:42
-- AI Model: gpt-5 (openai)
-- Total roles migrated: 36
-- Average confidence: 0.84
-- Zero circular references - All parents are existing roles
-- Uses MIN(id) query for accurate base_id calculation

BEGIN;

-- ============================================================
-- BACKUP EXISTING DATA
-- ============================================================

CREATE TABLE IF NOT EXISTS railway.public.sub_roles_backup_016_fixed AS
SELECT * FROM railway.public.sub_roles;

CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016_fixed AS
SELECT * FROM railway.public.role_sub_role;

-- ============================================================
-- INSERT NEW SUB-ROLES
-- ============================================================

DO $$
DECLARE
    v_next_id INT;
BEGIN
    -- Get next available sub_role ID
    SELECT COALESCE(MAX(id), 0) + 1 INTO v_next_id FROM railway.public.sub_roles;

    -- Insert all 36 new sub-roles with AI-generated data
    INSERT INTO railway.public.sub_roles (id, "Sub_Role", "NameKnown_Sub_Role", "Synonyms_Sub_Role")
    VALUES
        -- bioinformatics scientists (parent: computer and information research scientist, conf: 0.90)
        (v_next_id + 0, 'bioinformatics scientists', 'Bioinformatics Scientist',
         ARRAY['Bioinformatician', 'Bioinformatics Research Scientist', 'Computational Biologist', 'Computational Genomics Scientist', 'Genomics Data Scientist', 'NGS Data Scientist', 'Bioinformatics Scientists']),

        -- bioinformatics technicians (parent: software developer, conf: 0.82)
        (v_next_id + 1, 'bioinformatics technicians', 'Bioinformatics Technician',
         ARRAY['Bioinformatics Tech', 'Bioinformatics Technicians', 'Computational Biology Technician', 'Bioinformatics Lab Technician', 'Bioinformatics Technologist']),

        -- biostatisticians (parent: computer and information research scientist, conf: 0.78)
        (v_next_id + 2, 'biostatisticians', 'Biostatistician',
         ARRAY['Biostatisticians', 'Medical Statistician', 'Clinical Statistician', 'Biometrics Statistician', 'Biostatistics Scientist']),

        -- blockchain engineers (parent: software developer, conf: 0.92)
        (v_next_id + 3, 'blockchain engineers', 'Blockchain Engineer',
         ARRAY['Blockchain Engineers', 'Blockchain Developer', 'Blockchain Dev', 'Smart Contract Engineer', 'Web3 Engineer']),

        -- business intelligence analysts (parent: computer systems analyst, conf: 0.88)
        (v_next_id + 4, 'business intelligence analysts', 'Business Intelligence Analyst',
         ARRAY['BI Analyst', 'Business Intelligence Analysts', 'Business Intelligence Specialist', 'Reporting Analyst', 'MI Analyst']),

        -- computer hardware engineers (parent: computer systems engineer, conf: 0.82)
        (v_next_id + 5, 'computer hardware engineers', 'Computer Hardware Engineer',
         ARRAY['Hardware Engineer', 'Hardware Design Engineer', 'Computer Hardware Engineers', 'HW Engineer', 'Computer Hardware Designer']),

        -- computer network support specialists (parent: network and computer systems administrator, conf: 0.90)
        (v_next_id + 6, 'computer network support specialists', 'Computer Network Support Specialist',
         ARRAY['Network Support Specialist', 'Computer Network Support Specialists', 'Network Support Technician', 'Network Support Engineer', 'NOC Technician']),

        -- computer numerically controlled tool programmers (parent: computer programmer, conf: 0.87)
        (v_next_id + 7, 'computer numerically controlled tool programmers', 'CNC Programmer',
         ARRAY['Computer Numerical Control Programmer', 'CNC Programming Specialist', 'CAM Programmer', 'G-code Programmer', 'CNC Programmers']),

        -- data scientists (parent: computer and information research scientist, conf: 0.80)
        (v_next_id + 8, 'data scientists', 'Data Scientist',
         ARRAY['Data Scientists', 'DS', 'Machine Learning Scientist', 'ML Scientist', 'Research Data Scientist']),

        -- data warehousing specialists (parent: database architect, conf: 0.90)
        (v_next_id + 9, 'data warehousing specialists', 'Data Warehousing Specialist',
         ARRAY['Data Warehouse Specialist', 'Data Warehouse Engineer', 'Data Warehouse Developer', 'ETL Developer', 'DWH Specialist']),

        -- database administrators (parent: database architect, conf: 0.93)
        (v_next_id + 10, 'database administrators', 'Database Administrator',
         ARRAY['DBA', 'Database Admin', 'Database Administrators', 'SQL Database Administrator', 'Oracle DBA']),

        -- digital forensics analysts (parent: information security analyst, conf: 0.96)
        (v_next_id + 11, 'digital forensics analysts', 'Digital Forensics Analyst',
         ARRAY['Computer Forensics Analyst', 'Forensic Computer Analyst', 'Digital Forensic Examiner', 'DFIR Analyst', 'Digital Forensics Analysts']),

        -- fuel cell engineers (parent: computer systems engineer, conf: 0.58)
        (v_next_id + 12, 'fuel cell engineers', 'Fuel Cell Engineer',
         ARRAY['Fuel Cell Systems Engineer', 'Hydrogen Fuel Cell Engineer', 'Fuel Cell Stack Engineer', 'PEM Fuel Cell Engineer', 'SOFC Engineer']),

        -- geographic information systems technologists and technicians (parent: computer systems analyst, conf: 0.82)
        (v_next_id + 13, 'geographic information systems technologists and technicians', 'GIS Technologist',
         ARRAY['Geographic Information Systems Technologist', 'GIS Technician', 'Geospatial Technologist', 'GIS Tech', 'Geospatial Technician']),

        -- health informatics specialists (parent: computer systems analyst, conf: 0.90)
        (v_next_id + 14, 'health informatics specialists', 'Health Informatics Specialist',
         ARRAY['Clinical Informatics Specialist', 'Health Informatics Analyst', 'Healthcare Informatics Specialist', 'Electronic Health Record (EHR) Analyst', 'Health Informatics Specialists']),

        -- information technology project managers (parent: computer and information systems manager, conf: 1.00)
        (v_next_id + 15, 'information technology project managers', 'Information Technology Project Manager',
         ARRAY['Information Technology Project Manager', 'Information Technology Project Managers', 'IT Project Manager', 'IT Project Managers', 'IT PM', 'Technical Project Manager', 'Technology Project Manager', 'ICT Project Manager']),

        -- mechatronics engineers (parent: computer systems engineer, conf: 0.82)
        (v_next_id + 16, 'mechatronics engineers', 'Mechatronics Engineer',
         ARRAY['Mechatronics Engineers', 'Mechatronic Engineer', 'Mechatronics Design Engineer', 'Electromechanical Engineer', 'Mechatronics Eng.']),

        -- microsystems engineers (parent: computer systems engineer, conf: 0.78)
        (v_next_id + 17, 'microsystems engineers', 'Microsystems Engineer',
         ARRAY['Micro Systems Engineer', 'Microsystems Engineers', 'MEMS Engineer', 'Microsoft Systems Engineer', 'MCSE']),

        -- models (parent: software developer, conf: 0.68)
        (v_next_id + 18, 'models', 'Model',
         ARRAY['Modeler', 'Modeller', 'Model Developer', 'Model Engineer', 'ML Modeler']),

        -- nanosystems engineers (parent: computer and information research scientist, conf: 0.62)
        (v_next_id + 19, 'nanosystems engineers', 'Nanosystems Engineer',
         ARRAY['Nanosystems Engineers', 'Nanotechnology Engineer', 'Nano Engineer', 'Nano Systems Engineer', 'Nanotech Engineer']),

        -- operations research analysts (parent: computer and information research scientist, conf: 0.78)
        (v_next_id + 20, 'operations research analysts', 'Operations Research Analyst',
         ARRAY['Operations Research Analysts', 'OR Analyst', 'O.R. Analyst', 'Operational Research Analyst', 'Operations Researcher']),

        -- penetration testers (parent: information security analyst, conf: 0.98)
        (v_next_id + 21, 'penetration testers', 'Penetration Tester',
         ARRAY['Pen Tester', 'Pentester', 'Ethical Hacker', 'Red Team Specialist', 'Penetration Testers']),

        -- photonics engineers (parent: computer and information research scientist, conf: 0.50)
        (v_next_id + 22, 'photonics engineers', 'Photonics Engineer',
         ARRAY['Optical Engineer', 'Optical Systems Engineer', 'Laser Engineer', 'Integrated Photonics Engineer', 'Photonics Engineers']),

        -- quality control analysts (parent: quality control systems manager, conf: 0.88)
        (v_next_id + 23, 'quality control analysts', 'Quality Control Analyst',
         ARRAY['QC Analyst', 'Quality Control Specialist', 'Quality Analyst', 'Quality Control Officer', 'Quality Control Analysts']),

        -- radio frequency identification device specialists (parent: computer systems engineer, conf: 0.88)
        (v_next_id + 24, 'radio frequency identification device specialists', 'RFID Specialist',
         ARRAY['RFID Engineer', 'RFID Systems Specialist', 'RFID Integration Engineer', 'Radio-Frequency Identification Specialist', 'RFID Technician']),

        -- remote sensing scientists and technologists (parent: computer and information research scientist, conf: 0.86)
        (v_next_id + 25, 'remote sensing scientists and technologists', 'Remote Sensing Scientist',
         ARRAY['Remote Sensing Research Scientist', 'Earth Observation Scientist', 'Geospatial Scientist', 'Remote Sensing Specialist', 'Remote Sensing Scientists']),

        -- robotics engineers (parent: computer systems engineer, conf: 0.88)
        (v_next_id + 26, 'robotics engineers', 'Robotics Engineer',
         ARRAY['Robotics Engineers', 'Roboticist', 'Robotics Software Engineer', 'ROS Engineer', 'Mechatronics Engineer']),

        -- robotics technicians (parent: computer systems engineer, conf: 0.82)
        (v_next_id + 27, 'robotics technicians', 'Robotics Technician',
         ARRAY['Robotics Tech', 'Robotics Engineering Technician', 'Robot Technician', 'Robotic Systems Technician', 'Robotics Technicians']),

        -- security management specialists (parent: security manager, conf: 0.88)
        (v_next_id + 28, 'security management specialists', 'Security Management Specialist',
         ARRAY['Security Management Specialists', 'Security Program Specialist', 'Corporate Security Specialist', 'Physical Security Specialist', 'Security Mgmt Specialist']),

        -- statistical assistants (parent: computer programmer, conf: 0.78)
        (v_next_id + 29, 'statistical assistants', 'Statistical Assistant',
         ARRAY['Statistical Assistant', 'Statistical Aide', 'Statistical Technician', 'Statistics Assistant', 'Stats Assistant']),

        -- statisticians (parent: computer and information research scientist, conf: 0.82)
        (v_next_id + 30, 'statisticians', 'Statistician',
         ARRAY['Statistical Analyst', 'Statisticians', 'Biostatistician', 'Mathematical Statistician', 'Quantitative Analyst (Quant)']),

        -- telecommunications engineering specialists (parent: computer network architect, conf: 0.86)
        (v_next_id + 31, 'telecommunications engineering specialists', 'Telecommunications Engineering Specialist',
         ARRAY['Telecommunications Engineer', 'Telecom Engineer', 'Telecoms Engineer', 'Telecommunications Network Engineer', 'Telecommunications Engineering Specialists']),

        -- validation engineers (parent: software quality assurance analyst and tester, conf: 0.83)
        (v_next_id + 32, 'validation engineers', 'Validation Engineer',
         ARRAY['Verification and Validation Engineer', 'V&V Engineer', 'Software Validation Engineer', 'Validation Test Engineer', 'Validation Engineers']),

        -- video game designers (parent: web and digital interface designer, conf: 0.80)
        (v_next_id + 33, 'video game designers', 'Video Game Designer',
         ARRAY['Game Designer', 'Video Game Designers', 'Video Games Designer', 'Gameplay Designer', 'Level Designer']),

        -- web administrators (parent: network and computer systems administrator, conf: 0.92)
        (v_next_id + 34, 'web administrators', 'Web Administrator',
         ARRAY['Webmaster', 'Web Admin', 'Website Administrator', 'Web Systems Administrator', 'Web Administrators']),

        -- web developers (parent: software developer, conf: 0.98)
        (v_next_id + 35, 'web developers', 'Web Developer',
         ARRAY['Web Developers', 'Web Engineer', 'Web Application Developer', 'Front-End Web Developer', 'Web Dev']);

    RAISE NOTICE 'Inserted 36 new sub-roles starting from ID %', v_next_id;
END $$;

-- ============================================================
-- CREATE ROLE-SUBROLE MAPPINGS
-- ============================================================

DO $$
DECLARE
    v_base_id INT;
    v_mapping RECORD;
BEGIN
    -- Get the minimum ID from newly created sub-roles
    SELECT MIN(id) INTO v_base_id FROM railway.public.sub_roles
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

    -- Create mapping array (parent_role_id, idx_offset)
    FOR v_mapping IN
        SELECT * FROM (VALUES
            (23, 0),  -- bioinformatics scientist → computer and information research scientist
            (44, 1),  -- bioinformatics technician → software developer
            (23, 2),  -- biostatistician → computer and information research scientist
            (44, 3),  -- blockchain engineers → software developer
            (19, 4),  -- business intelligence analyst → computer systems analyst
            (15, 5),  -- computer hardware engineer → computer systems engineer
            (1, 6),  -- computer network support specialist → network and computer systems administrator
            (39, 7),  -- cnc programmers → computer programmer
            (23, 8),  -- data scientist → computer and information research scientist
            (10, 9),  -- data warehousing specialist → database architect
            (10, 10),  -- database administrator → database architect
            (36, 11),  -- digital forensics analyst → information security analyst
            (15, 12),  -- fuel cell engineer → computer systems engineer
            (19, 13),  -- gis technologist → computer systems analyst
            (19, 14),  -- health informatics specialist → computer systems analyst
            (9, 15),  -- information technology project manager → computer and information systems manager
            (15, 16),  -- mechatronics engineer → computer systems engineer
            (15, 17),  -- microsystems engineer → computer systems engineer
            (44, 18),  -- model → software developer
            (23, 19),  -- nanosystems engineer → computer and information research scientist
            (23, 20),  -- operations research analyst → computer and information research scientist
            (36, 21),  -- penetration tester → information security analyst
            (23, 22),  -- photonics engineer → computer and information research scientist
            (20, 23),  -- quality control analyst → quality control systems manager
            (15, 24),  -- rfid specialist → computer systems engineer
            (23, 25),  -- remote sensing scientist → computer and information research scientist
            (15, 26),  -- robotics engineers → computer systems engineer
            (15, 27),  -- robotics technician → computer systems engineer
            (21, 28),  -- security management specialist → security manager
            (39, 29),  -- statistical assistant → computer programmer
            (23, 30),  -- statistician → computer and information research scientist
            (13, 31),  -- telecommunications engineering specialist → computer network architect
            (31, 32),  -- validation engineer → software quality assurance analyst and tester
            (40, 33),  -- video game designer → web and digital interface designer
            (1, 34),  -- web administrator → network and computer systems administrator
            (44, 35)  -- web developer → software developer
        ) AS t(parent_role_id, idx_offset)
    LOOP
        -- Only insert if mapping doesn't exist
        IF NOT EXISTS (
            SELECT 1 FROM railway.public.role_sub_role
            WHERE id_role = v_mapping.parent_role_id
              AND id_sub_role = v_base_id + v_mapping.idx_offset
        ) THEN
            INSERT INTO railway.public.role_sub_role (id_role, id_sub_role)
            VALUES (v_mapping.parent_role_id, v_base_id + v_mapping.idx_offset);
        END IF;
    END LOOP;

    RAISE NOTICE 'Created 36 role-subrole mappings starting from sub_role ID %', v_base_id;
END $$;

-- ============================================================
-- VALIDATION QUERIES
-- ============================================================

-- Count new sub-roles
SELECT 'New sub-roles created' as check_type, COUNT(*) as result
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

-- Verify role-subrole mappings
SELECT 'Role-subrole mappings created' as check_type, COUNT(*) as result
FROM railway.public.role_sub_role rsr
JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id
WHERE rsr.id_role IN (23,44,23,44,19,15,1,39,23,10,10,36,15,19,19,9,15,15,44,23,23,36,23,20,15,23,15,15,21,39,23,13,31,40,1,44);

-- Show parent distribution
SELECT r."Role" as parent_role, COUNT(*) as sub_role_count
FROM railway.public.role_sub_role rsr
JOIN railway.public.roles r ON rsr.id_role = r.id
JOIN railway.public.sub_roles sr ON rsr.id_sub_role = sr.id
WHERE sr."Sub_Role" IN (
    'bioinformatics scientists',
    'bioinformatics technicians',
    'biostatisticians',
    'blockchain engineers',
    'business intelligence analysts'
)
GROUP BY r."Role"
ORDER BY sub_role_count DESC;

COMMIT;