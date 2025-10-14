-- Migration 016: AI-Powered Roles to Sub-Roles Migration (Complete)
-- Generated: 2 October 2025, 23:28:21
-- AI Model: GPT-4o (OpenAI)
-- Total roles migrated: 36
-- Average confidence: 1.00
-- Search method: By role name (railway.public.roles.Role field)

-- ============================================================
-- BACKUP EXISTING DATA
-- ============================================================

CREATE TABLE IF NOT EXISTS railway.public.roles_backup_016_complete AS
SELECT * FROM railway.public.roles
WHERE id IN (37,11,38,7,22,28,24,6,42,35,36,17,18,19,20,31,16,27,40,51,21,39,26,23,47,41,43,13,45,48,30,32,34,50,49,44);

CREATE TABLE IF NOT EXISTS railway.public.role_sub_role_backup_016_complete AS
SELECT * FROM railway.public.role_sub_role
WHERE id_role IN (37,11,38,7,22,28,24,6,42,35,36,17,18,19,20,31,16,27,40,51,21,39,26,23,47,41,43,13,45,48,30,32,34,50,49,44);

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
        -- bioinformatics scientists
        (v_next_id, 'bioinformatics scientists', 'Bioinformatics Scientist',
         ARRAY['Computational Biologist', 'Bioinformatics Analyst', 'Genomics Scientist', 'Bioinformatics Researcher', 'Computational Genomics Specialist']),

        -- bioinformatics technicians
        (v_next_id + 1, 'bioinformatics technicians', 'Bioinformatics Technician',
         ARRAY['Bioinformatics Lab Technician', 'Genomics Technician', 'Computational Biology Technician', 'Bioinformatics Specialist', 'Bioinformatics Support Technician']),

        -- biostatisticians
        (v_next_id + 2, 'biostatisticians', 'Biostatistician',
         ARRAY['Biostatistics Analyst', 'Clinical Biostatistician', 'Statistical Geneticist', 'Epidemiology Statistician', 'Quantitative Biologist']),

        -- blockchain engineers
        (v_next_id + 3, 'blockchain engineers', 'Blockchain Engineer',
         ARRAY['Blockchain Developer', 'Distributed Ledger Engineer', 'Smart Contract Developer', 'Cryptocurrency Engineer', 'Decentralized Applications Engineer']),

        -- business intelligence analysts
        (v_next_id + 4, 'business intelligence analysts', 'Business Intelligence Analyst',
         ARRAY['BI Analyst', 'Business Data Analyst', 'Reporting Analyst', 'Analytics Specialist', 'Business Intelligence Consultant']),

        -- computer hardware engineers
        (v_next_id + 5, 'computer hardware engineers', 'Computer Hardware Engineer',
         ARRAY['Hardware Engineer', 'Computer Engineer', 'Electronics Engineer', 'Hardware Design Engineer', 'Embedded Systems Engineer']),

        -- computer network support specialists
        (v_next_id + 6, 'computer network support specialists', 'Computer Network Support Specialist',
         ARRAY['Network Support Technician', 'Network Analyst', 'IT Network Support', 'Network Administrator', 'Network Support Engineer']),

        -- computer numerically controlled tool programmers
        (v_next_id + 7, 'computer numerically controlled tool programmers', 'CNC Programmer',
         ARRAY['CNC Machinist', 'CNC Technician', 'Numerical Control Programmer', 'Computer Numerical Control Programmer', 'CAD/CAM Programmer']),

        -- data scientists
        (v_next_id + 8, 'data scientists', 'Data Scientist',
         ARRAY['Machine Learning Scientist', 'Data Analyst', 'Quantitative Analyst', 'Predictive Modeler', 'AI Scientist']),

        -- data warehousing specialists
        (v_next_id + 9, 'data warehousing specialists', 'Data Warehousing Specialist',
         ARRAY['Data Warehouse Architect', 'ETL Developer', 'Data Engineer', 'Business Intelligence Developer', 'Data Integration Specialist']),

        -- database administrators
        (v_next_id + 10, 'database administrators', 'Database Administrator',
         ARRAY['DBA', 'Database Manager', 'SQL Administrator', 'Database Engineer', 'Database Analyst']),

        -- digital forensics analysts
        (v_next_id + 11, 'digital forensics analysts', 'Digital Forensics Analyst',
         ARRAY['Cyber Forensics Analyst', 'Computer Forensics Investigator', 'Forensic Analyst', 'Cyber Crime Analyst', 'Digital Investigator']),

        -- fuel cell engineers
        (v_next_id + 12, 'fuel cell engineers', 'Fuel Cell Engineer',
         ARRAY['Hydrogen Energy Engineer', 'Fuel Cell Developer', 'Electrochemical Engineer', 'Energy Systems Engineer', 'Renewable Energy Engineer']),

        -- geographic information systems technologists and technicians
        (v_next_id + 13, 'geographic information systems technologists and technicians', 'GIS Technologist',
         ARRAY['GIS Specialist', 'Geographic Information Systems Analyst', 'Geospatial Technician', 'Mapping Technician', 'GIS Analyst']),

        -- health informatics specialists
        (v_next_id + 14, 'health informatics specialists', 'Health Informatics Specialist',
         ARRAY['Medical Informatics Specialist', 'Clinical Informatics Analyst', 'Healthcare Data Analyst', 'Health IT Specialist', 'Biomedical Informatics Specialist']),

        -- information technology project managers
        (v_next_id + 15, 'information technology project managers', 'Information Technology Project Manager',
         ARRAY['IT Project Manager', 'Technology Project Manager', 'IT Program Manager', 'Software Project Manager', 'Systems Project Manager']),

        -- mechatronics engineers
        (v_next_id + 16, 'mechatronics engineers', 'Mechatronics Engineer',
         ARRAY['Robotics Engineer', 'Automation Engineer', 'Electromechanical Engineer', 'Mechatronics Systems Engineer', 'Control Systems Engineer']),

        -- microsystems engineers
        (v_next_id + 17, 'microsystems engineers', 'Microsystems Engineer',
         ARRAY['MEMS Engineer', 'Microelectromechanical Systems Engineer', 'Micro-Engineering Specialist', 'Microfabrication Engineer', 'Nanotechnology Engineer']),

        -- models
        (v_next_id + 18, 'models', 'Professional Model',
         ARRAY['Fashion Model', 'Commercial Model', 'Runway Model', 'Editorial Model', 'Print Model']),

        -- nanosystems engineers
        (v_next_id + 19, 'nanosystems engineers', 'Nanosystems Engineer',
         ARRAY['Nanotechnology Engineer', 'Nanomaterials Engineer', 'Nanoelectronics Engineer', 'Nanoscale Engineer', 'Molecular Engineer']),

        -- operations research analysts
        (v_next_id + 20, 'operations research analysts', 'Operations Research Analyst',
         ARRAY['OR Analyst', 'Management Scientist', 'Decision Analyst', 'Optimization Analyst', 'Quantitative Analyst']),

        -- penetration testers
        (v_next_id + 21, 'penetration testers', 'Penetration Tester',
         ARRAY['Ethical Hacker', 'Security Tester', 'Pen Tester', 'Vulnerability Assessor', 'Red Team Member']),

        -- photonics engineers
        (v_next_id + 22, 'photonics engineers', 'Photonics Engineer',
         ARRAY['Optical Engineer', 'Laser Engineer', 'Optoelectronics Engineer', 'Photonics Systems Engineer', 'Light Technology Engineer']),

        -- quality control analysts
        (v_next_id + 23, 'quality control analysts', 'Quality Control Analyst',
         ARRAY['QC Analyst', 'Quality Assurance Analyst', 'Quality Inspector', 'QA/QC Analyst', 'Product Quality Analyst']),

        -- radio frequency identification device specialists
        (v_next_id + 24, 'radio frequency identification device specialists', 'RFID Specialist',
         ARRAY['RFID Engineer', 'RFID Technician', 'Radio Frequency Specialist', 'RFID Systems Analyst', 'Wireless Technology Specialist']),

        -- remote sensing scientists and technologists
        (v_next_id + 25, 'remote sensing scientists and technologists', 'Remote Sensing Scientist',
         ARRAY['Remote Sensing Analyst', 'Geospatial Scientist', 'Earth Observation Specialist', 'Satellite Data Analyst', 'Environmental Remote Sensing Specialist']),

        -- robotics engineers
        (v_next_id + 26, 'robotics engineers', 'Robotics Engineer',
         ARRAY['Robot Engineer', 'Automation Robotics Engineer', 'Robotics Systems Engineer', 'Mechatronics Engineer', 'AI Robotics Engineer']),

        -- robotics technicians
        (v_next_id + 27, 'robotics technicians', 'Robotics Technician',
         ARRAY['Robot Technician', 'Automation Technician', 'Robotics Maintenance Technician', 'Industrial Robotics Technician', 'Mechatronics Technician']),

        -- security management specialists
        (v_next_id + 28, 'security management specialists', 'Security Management Specialist',
         ARRAY['Security Manager', 'Information Security Manager', 'Cybersecurity Manager', 'IT Security Specialist', 'Security Operations Manager']),

        -- statistical assistants
        (v_next_id + 29, 'statistical assistants', 'Statistical Assistant',
         ARRAY['Statistics Assistant', 'Data Collection Assistant', 'Research Assistant', 'Statistical Support Specialist', 'Survey Assistant']),

        -- statisticians
        (v_next_id + 30, 'statisticians', 'Statistician',
         ARRAY['Data Statistician', 'Statistical Analyst', 'Quantitative Analyst', 'Applied Statistician', 'Biostatistician']),

        -- telecommunications engineering specialists
        (v_next_id + 31, 'telecommunications engineering specialists', 'Telecommunications Engineering Specialist',
         ARRAY['Telecom Engineer', 'Telecommunications Specialist', 'Network Engineer', 'Wireless Communications Engineer', 'Telecommunications Systems Engineer']),

        -- validation engineers
        (v_next_id + 32, 'validation engineers', 'Validation Engineer',
         ARRAY['Validation Specialist', 'QA Validation Engineer', 'Test Validation Engineer', 'Process Validation Engineer', 'Equipment Validation Engineer']),

        -- video game designers
        (v_next_id + 33, 'video game designers', 'Video Game Designer',
         ARRAY['Game Designer', 'Level Designer', 'Gameplay Designer', 'Game Developer', 'Interactive Media Designer']),

        -- web administrators
        (v_next_id + 34, 'web administrators', 'Web Administrator',
         ARRAY['Website Administrator', 'Webmaster', 'Web Systems Administrator', 'Web Operations Specialist', 'Web Server Administrator']),

        -- web developers
        (v_next_id + 35, 'web developers', 'Web Developer',
         ARRAY['Web Programmer', 'Full Stack Developer', 'Front-End Developer', 'Back-End Developer', 'Web Engineer']);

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
    -- Get the base ID where we started inserting sub-roles
    SELECT COALESCE(MAX(id), 0) - 35 INTO v_base_id FROM railway.public.sub_roles;

    -- Create mapping array (parent_role_id, offset_from_base)
    FOR v_mapping IN
        SELECT * FROM (VALUES
            (37, 0),  -- bioinformatics scientist
            (11, 1),  -- bioinformatics technician
            (38, 2),  -- biostatistician
            (7, 3),   -- blockchain engineers
            (22, 4),  -- business intelligence analyst
            (28, 5),  -- computer hardware engineer
            (24, 6),  -- computer network support specialist
            (6, 7),   -- cnc programmers
            (42, 8),  -- data scientist
            (35, 9),  -- data warehousing specialist
            (36, 10), -- database administrator
            (17, 11), -- digital forensics analyst
            (18, 12), -- fuel cell engineer
            (19, 13), -- gis technologist
            (20, 14), -- health informatics specialist
            (31, 15), -- information technology project manager
            (16, 16), -- mechatronics engineer
            (27, 17), -- microsystems engineer
            (40, 18), -- model
            (51, 19), -- nanosystems engineer
            (21, 20), -- operations research analyst
            (39, 21), -- penetration tester
            (26, 22), -- photonics engineer
            (23, 23), -- quality control analyst
            (47, 24), -- rfid specialist
            (41, 25), -- remote sensing scientist
            (43, 26), -- robotics engineers
            (13, 27), -- robotics technician
            (45, 28), -- security management specialist
            (48, 29), -- statistical assistant
            (30, 30), -- statistician
            (32, 31), -- telecommunications engineering specialist
            (34, 32), -- validation engineer
            (50, 33), -- video game designer
            (49, 34), -- web administrator
            (44, 35)  -- web developer
        ) AS t(parent_role_id, offset)
    LOOP
        INSERT INTO railway.public.role_sub_role (id_role, id_sub_role)
        VALUES (v_mapping.parent_role_id, v_base_id + v_mapping.offset)
        ON CONFLICT (id_role, id_sub_role) DO NOTHING;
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
WHERE rsr.id_role IN (37,11,38,7,22,28,24,6,42,35,36,17,18,19,20,31,16,27,40,51,21,39,26,23,47,41,43,13,45,48,30,32,34,50,49,44);

-- Show detailed mapping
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
WHERE r.id IN (37,11,38,7,22,28,24,6,42,35,36,17,18,19,20,31,16,27,40,51,21,39,26,23,47,41,43,13,45,48,30,32,34,50,49,44)
ORDER BY r.id;
