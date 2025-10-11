-- Migration 016: AI-Powered Roles to Sub-Roles (CATEGORIZED)
-- Generated: 2025-10-03 00:14:03
-- AI Model: gpt-5 (openai)
-- Total roles migrated: 36
-- Average confidence: 0.88

-- ============================================================
-- BACKUP EXISTING DATA
-- ============================================================

CREATE TABLE IF NOT EXISTS railway.public.roles_backup_016_categorized AS
SELECT * FROM railway.public.roles
WHERE id IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016_categorized AS
SELECT * FROM railway.public.role_sub_role
WHERE id_role IN (37,11,38,7,22,28,24,6,42,35,34,49,47,3,18,14,25,48,51,17,12,8,16,33,2,4,5,45,26,29,30,27,41,50,43,32);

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
        -- bioinformatics scientists (parent: data scientist, conf: 0.90)
        (v_next_id + 0, 'bioinformatics scientists', 'Bioinformatics Scientist',
         ARRAY['Bioinformatician', 'Bioinformatics Scientists', 'Computational Biologist', 'Genomic Data Scientist', 'Bioinfo Scientist']),

        -- bioinformatics technicians (parent: bioinformatics scientist, conf: 0.88)
        (v_next_id + 1, 'bioinformatics technicians', 'Bioinformatics Technician',
         ARRAY['Bioinformatics Technologist', 'Bioinformatics Tech', 'Bioinformatics Technicians', 'Computational Biology Technician', 'NGS Technician']),

        -- biostatisticians (parent: statistician, conf: 0.96)
        (v_next_id + 2, 'biostatisticians', 'Biostatistician',
         ARRAY['Biostatisticians', 'Clinical Biostatistician', 'Clinical Statistician', 'Public Health Statistician', 'Biometrics Statistician']),

        -- blockchain engineers (parent: software developer, conf: 0.92)
        (v_next_id + 3, 'blockchain engineers', 'Blockchain Engineer',
         ARRAY['Blockchain Engineers', 'Blockchain Developer', 'Web3 Engineer', 'DLT Engineer', 'Blockchain Dev']),

        -- business intelligence analysts (parent: data scientist, conf: 0.94)
        (v_next_id + 4, 'business intelligence analysts', 'Business Intelligence Analyst',
         ARRAY['BI Analyst', 'Business Intelligence Analysts', 'Business Intelligence Specialist', 'BI Reporting Analyst', 'Business Intelligence Consultant']),

        -- computer hardware engineers (parent: computer systems engineer, conf: 0.86)
        (v_next_id + 5, 'computer hardware engineers', 'Computer Hardware Engineer',
         ARRAY['Hardware Engineer', 'Computer Hardware Engineers', 'HW Engineer', 'Hardware Design Engineer', 'Digital Hardware Engineer']),

        -- computer network support specialists (parent: network and computer systems administrator, conf: 0.95)
        (v_next_id + 6, 'computer network support specialists', 'Computer Network Support Specialist',
         ARRAY['Network Support Specialist', 'Computer Network Support Specialists', 'Network Support Technician', 'NOC Technician', 'Network Support Engineer']),

        -- computer numerically controlled tool programmers (parent: computer programmer, conf: 0.90)
        (v_next_id + 7, 'computer numerically controlled tool programmers', 'CNC Programmer',
         ARRAY['CNC Programmers', 'G-code Programmer', 'CAM Programmer', 'NC Programmer', 'Numerical Control Programmer']),

        -- data scientists (parent: statistician, conf: 0.90)
        (v_next_id + 8, 'data scientists', 'Data Scientist',
         ARRAY['Data Scientists', 'DS', 'Machine Learning Scientist', 'ML Scientist', 'Data Science Specialist']),

        -- data warehousing specialists (parent: database architect, conf: 0.90)
        (v_next_id + 9, 'data warehousing specialists', 'Data Warehousing Specialist',
         ARRAY['Data Warehouse Specialist', 'Data Warehousing Engineer', 'Data Warehouse Architect', 'ETL Developer', 'Data Warehousing Specialists']),

        -- database administrators (parent: network and computer systems administrator, conf: 0.88)
        (v_next_id + 10, 'database administrators', 'Database Administrator',
         ARRAY['DBA', 'Database Admin', 'Database Administrators', 'SQL Server Administrator', 'Oracle DBA']),

        -- digital forensics analysts (parent: information security analyst, conf: 0.95)
        (v_next_id + 11, 'digital forensics analysts', 'Digital Forensics Analyst',
         ARRAY['Digital Forensic Analyst', 'Digital Forensics Analysts', 'Computer Forensics Analyst', 'Forensic Computer Analyst', 'DFIR Analyst']),

        -- fuel cell engineers (parent: mechatronics engineer, conf: 0.82)
        (v_next_id + 12, 'fuel cell engineers', 'Fuel Cell Engineer',
         ARRAY['Fuel Cell Engineers', 'Fuel-Cell Engineer', 'Fuel Cell Systems Engineer', 'FC Engineer', 'PEM Fuel Cell Engineer']),

        -- geographic information systems technologists and technicians (parent: data scientist, conf: 0.82)
        (v_next_id + 13, 'geographic information systems technologists and technicians', 'GIS Technologist',
         ARRAY['Geographic Information Systems Technologist', 'GIS Technologists', 'GIS Technician', 'Geospatial Technologist', 'GIS Specialist']),

        -- health informatics specialists (parent: computer systems analyst, conf: 0.90)
        (v_next_id + 14, 'health informatics specialists', 'Health Informatics Specialist',
         ARRAY['Clinical Informatics Specialist', 'Health Informatics Analyst', 'HIT Specialist', 'EHR Analyst', 'Health Informatics Specialists']),

        -- information technology project managers (parent: computer and information systems manager, conf: 0.90)
        (v_next_id + 15, 'information technology project managers', 'Information Technology Project Manager',
         ARRAY['IT Project Manager', 'Information Technology PM', 'Technical Project Manager', 'ICT Project Manager', 'IT Programme Manager']),

        -- mechatronics engineers (parent: robotics engineers, conf: 0.87)
        (v_next_id + 16, 'mechatronics engineers', 'Mechatronics Engineer',
         ARRAY['Mechatronics Engineers', 'Mechatronic Engineer', 'Electromechanical Engineer', 'Automation Engineer', 'Controls Engineer']),

        -- microsystems engineers (parent: mechatronics engineer, conf: 0.88)
        (v_next_id + 17, 'microsystems engineers', 'Microsystems Engineer',
         ARRAY['MEMS Engineer', 'Microsystems Engineers', 'MEMS Design Engineer', 'Microfabrication Engineer', 'Micro-Systems Engineer']),

        -- models (parent: data scientist, conf: 0.60)
        (v_next_id + 18, 'models', 'Model',
         ARRAY['Modeler', 'Modeller', 'Modelers', 'Stat Modeler', 'ML Modeler']),

        -- nanosystems engineers (parent: microsystems engineer, conf: 0.88)
        (v_next_id + 19, 'nanosystems engineers', 'Nanosystems Engineer',
         ARRAY['Nano Engineer', 'Nanotechnology Engineer', 'Nanofabrication Engineer', 'NEMS Engineer', 'Nanosystems Engineers']),

        -- operations research analysts (parent: data scientist, conf: 0.88)
        (v_next_id + 20, 'operations research analysts', 'Operations Research Analyst',
         ARRAY['OR Analyst', 'Operational Research Analyst', 'Operations Research Specialist', 'Decision Scientist', 'Operations Research Analysts']),

        -- penetration testers (parent: information security analyst, conf: 0.96)
        (v_next_id + 21, 'penetration testers', 'Penetration Tester',
         ARRAY['Pen Tester', 'Pentester', 'Penetration Testers', 'Ethical Hacker', 'Red Team Operator']),

        -- photonics engineers (parent: microsystems engineer, conf: 0.78)
        (v_next_id + 22, 'photonics engineers', 'Photonics Engineer',
         ARRAY['Optical Engineer', 'Optoelectronics Engineer', 'Photonic Systems Engineer', 'Fiber Optics Engineer', 'Fibre Optics Engineer']),

        -- quality control analysts (parent: quality control systems manager, conf: 0.82)
        (v_next_id + 23, 'quality control analysts', 'Quality Control Analyst',
         ARRAY['QC Analyst', 'Quality Control Analysts', 'Quality Control Specialist', 'Quality Analyst', 'Quality Control Officer']),

        -- radio frequency identification device specialists (parent: telecommunications engineering specialist, conf: 0.86)
        (v_next_id + 24, 'radio frequency identification device specialists', 'RFID Specialist',
         ARRAY['RFID Engineer', 'Radio-Frequency Identification Specialist', 'RFID Systems Specialist', 'RFID Technician', 'RFID Consultant']),

        -- remote sensing scientists and technologists (parent: data scientist, conf: 0.86)
        (v_next_id + 25, 'remote sensing scientists and technologists', 'Remote Sensing Scientist',
         ARRAY['Remote Sensing Analyst', 'Remote Sensing Researcher', 'Earth Observation (EO) Scientist', 'RS Scientist', 'Remote Sensing Scientists']),

        -- robotics engineers (parent: mechatronics engineer, conf: 0.95)
        (v_next_id + 26, 'robotics engineers', 'Robotics Engineer',
         ARRAY['Robotics Engineer', 'Robotics Engineers', 'Roboticist', 'Robot Systems Engineer', 'Automation Engineer (Robotics)']),

        -- robotics technicians (parent: robotics engineers, conf: 0.90)
        (v_next_id + 27, 'robotics technicians', 'Robotics Technician',
         ARRAY['Robotics Engineering Technician', 'Robotics Tech', 'Industrial Robotics Technician', 'Robotics Maintenance Technician', 'Robotics Technicians']),

        -- security management specialists (parent: security manager, conf: 0.90)
        (v_next_id + 28, 'security management specialists', 'Security Management Specialist',
         ARRAY['Information Security Management Specialist', 'Cyber Security Management Specialist', 'Security Governance, Risk & Compliance (GRC) Specialist', 'Security Program Specialist', 'Security Management Consultant']),

        -- statistical assistants (parent: statistician, conf: 0.92)
        (v_next_id + 29, 'statistical assistants', 'Statistical Assistant',
         ARRAY['Statistical Assistants', 'Statistics Assistant', 'Stat Assistant', 'Statistical Aide', 'Statistical Technician']),

        -- statisticians (parent: data scientist, conf: 0.90)
        (v_next_id + 30, 'statisticians', 'Statistician',
         ARRAY['Statistician', 'Statisticians', 'Statistical Analyst', 'Applied Statistician', 'Statistical Scientist']),

        -- telecommunications engineering specialists (parent: computer network architect, conf: 0.90)
        (v_next_id + 31, 'telecommunications engineering specialists', 'Telecommunications Engineering Specialist',
         ARRAY['Telecommunications Engineering Specialists', 'Telecom Engineering Specialist', 'Telecommunications Engineer', 'Telecom Network Engineer', 'Telecoms Engineer']),

        -- validation engineers (parent: software quality assurance analyst and tester, conf: 0.86)
        (v_next_id + 32, 'validation engineers', 'Validation Engineer',
         ARRAY['Verification and Validation Engineer', 'V&V Engineer', 'Validation Test Engineer', 'Software Validation Engineer', 'Validation Engineers']),

        -- video game designers (parent: software developer, conf: 0.88)
        (v_next_id + 33, 'video game designers', 'Video Game Designer',
         ARRAY['Game Designer', 'Video Game Designers', 'Gameplay Designer', 'Level Designer', 'Videogame Designer']),

        -- web administrators (parent: network and computer systems administrator, conf: 0.86)
        (v_next_id + 34, 'web administrators', 'Web Administrator',
         ARRAY['Web Admin', 'Web Administrators', 'Webmaster', 'Website Administrator', 'Web Server Administrator']),

        -- web developers (parent: software developer, conf: 0.95)
        (v_next_id + 35, 'web developers', 'Web Developer',
         ARRAY['Web Developers', 'Web Application Developer', 'Full-Stack Developer', 'Front-End Developer', 'Back-End Developer']);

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
    -- Get the minimum ID from the newly created sub-roles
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
            (42, 0),  -- bioinformatics scientist → data scientist
            (37, 1),  -- bioinformatics technician → bioinformatics scientist
            (30, 2),  -- biostatistician → statistician
            (44, 3),  -- blockchain engineers → software developer
            (42, 4),  -- business intelligence analyst → data scientist
            (15, 5),  -- computer hardware engineer → computer systems engineer
            (1, 6),  -- computer network support specialist → network and computer systems administrator
            (39, 7),  -- cnc programmers → computer programmer
            (30, 8),  -- data scientist → statistician
            (10, 9),  -- data warehousing specialist → database architect
            (1, 10),  -- database administrator → network and computer systems administrator
            (36, 11),  -- digital forensics analyst → information security analyst
            (25, 12),  -- fuel cell engineer → mechatronics engineer
            (42, 13),  -- gis technologist → data scientist
            (19, 14),  -- health informatics specialist → computer systems analyst
            (9, 15),  -- information technology project manager → computer and information systems manager
            (5, 16),  -- mechatronics engineer → robotics engineers
            (25, 17),  -- microsystems engineer → mechatronics engineer
            (42, 18),  -- model → data scientist
            (48, 19),  -- nanosystems engineer → microsystems engineer
            (42, 20),  -- operations research analyst → data scientist
            (36, 21),  -- penetration tester → information security analyst
            (48, 22),  -- photonics engineer → microsystems engineer
            (20, 23),  -- quality control analyst → quality control systems manager
            (27, 24),  -- rfid specialist → telecommunications engineering specialist
            (42, 25),  -- remote sensing scientist → data scientist
            (25, 26),  -- robotics engineers → mechatronics engineer
            (5, 27),  -- robotics technician → robotics engineers
            (21, 28),  -- security management specialist → security manager
            (30, 29),  -- statistical assistant → statistician
            (42, 30),  -- statistician → data scientist
            (13, 31),  -- telecommunications engineering specialist → computer network architect
            (31, 32),  -- validation engineer → software quality assurance analyst and tester
            (44, 33),  -- video game designer → software developer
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
WHERE rsr.id_role IN (42,37,30,44,42,15,1,39,30,10,1,36,25,42,19,9,5,25,42,48,42,36,48,20,27,42,25,5,21,30,42,13,31,44,1,44);

-- Show detailed mapping with confidence scores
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
WHERE r.id IN (42,37,30,44,42,15,1,39,30,10,1,36,25,42,19,9,5,25,42,48,42,36,48,20,27,42,25,5,21,30,42,13,31,44,1,44)
ORDER BY r.id;