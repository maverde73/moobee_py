-- =====================================================
-- SCRIPT DI MIGRAZIONE DATABASE MOOBEE
-- Data: 19/01/2025
-- Versione: 1.0
-- =====================================================

-- Inizia transazione
BEGIN;

-- =====================================================
-- FASE 1: VERIFICA PRE-MIGRAZIONE
-- =====================================================

DO $$
DECLARE
    v_count INTEGER;
BEGIN
    -- Verifica esistenza tabella skills_sub_roles_grading
    SELECT COUNT(*)
    INTO v_count
    FROM information_schema.tables
    WHERE table_schema = 'public'
    AND table_name = 'skills_sub_roles_grading';

    IF v_count > 0 THEN
        RAISE NOTICE 'ATTENZIONE: Tabella skills_sub_roles_grading già esistente!';
    ELSE
        RAISE NOTICE 'OK: Tabella skills_sub_roles_grading non esiste, procedo con creazione';
    END IF;

    -- Verifica esistenza tabella skills_sub_roles_value
    SELECT COUNT(*)
    INTO v_count
    FROM information_schema.tables
    WHERE table_schema = 'public'
    AND table_name = 'skills_sub_roles_value';

    IF v_count > 0 THEN
        RAISE NOTICE 'ATTENZIONE: Tabella skills_sub_roles_value già esistente!';
    ELSE
        RAISE NOTICE 'OK: Tabella skills_sub_roles_value non esiste, procedo con creazione';
    END IF;

    -- Verifica esistenza campi Value e Grading
    SELECT COUNT(*)
    INTO v_count
    FROM information_schema.columns
    WHERE table_schema = 'public'
    AND table_name = 'extended_tech_skills_roles_descriptions_full'
    AND column_name IN ('Value', 'Grading');

    RAISE NOTICE 'Campi esistenti in extended_tech_skills_roles_descriptions_full: %', v_count;
END $$;

-- =====================================================
-- FASE 2: CREAZIONE NUOVE TABELLE
-- =====================================================

-- Creazione tabella skills_sub_roles_grading
CREATE TABLE IF NOT EXISTS public.skills_sub_roles_grading (
    id SERIAL PRIMARY KEY,
    id_skill INTEGER NOT NULL,
    id_sub_role INTEGER NOT NULL,
    grading INTEGER,

    -- Foreign Keys con CASCADE
    CONSTRAINT fk_skill_grading
        FOREIGN KEY (id_skill)
        REFERENCES public.skills(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_sub_role_grading
        FOREIGN KEY (id_sub_role)
        REFERENCES public.sub_roles(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    -- Unique constraint per evitare duplicati
    CONSTRAINT uq_skill_subrole_grading
        UNIQUE (id_skill, id_sub_role),

    -- Check constraint per validare il range (0-10)
    CONSTRAINT check_grading_range
        CHECK (grading IS NULL OR (grading >= 0 AND grading <= 10))
);

-- Indici per migliorare performance
CREATE INDEX IF NOT EXISTS idx_skill_grading
    ON public.skills_sub_roles_grading(id_skill);
CREATE INDEX IF NOT EXISTS idx_sub_role_grading
    ON public.skills_sub_roles_grading(id_sub_role);
CREATE INDEX IF NOT EXISTS idx_grading_value
    ON public.skills_sub_roles_grading(grading)
    WHERE grading IS NOT NULL;

-- Commento sulla tabella
COMMENT ON TABLE public.skills_sub_roles_grading IS
    'Tabella di mapping tra skills e sub_roles con valore di grading (0-10)';

-- Creazione tabella skills_sub_roles_value
CREATE TABLE IF NOT EXISTS public.skills_sub_roles_value (
    id SERIAL PRIMARY KEY,
    id_skill INTEGER NOT NULL,
    id_sub_role INTEGER NOT NULL,
    value FLOAT,

    -- Foreign Keys con CASCADE
    CONSTRAINT fk_skill_value
        FOREIGN KEY (id_skill)
        REFERENCES public.skills(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_sub_role_value
        FOREIGN KEY (id_sub_role)
        REFERENCES public.sub_roles(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    -- Unique constraint per evitare duplicati
    CONSTRAINT uq_skill_subrole_value
        UNIQUE (id_skill, id_sub_role),

    -- Check constraint per validare valori positivi
    CONSTRAINT check_value_positive
        CHECK (value IS NULL OR value >= 0)
);

-- Indici per migliorare performance
CREATE INDEX IF NOT EXISTS idx_skill_value
    ON public.skills_sub_roles_value(id_skill);
CREATE INDEX IF NOT EXISTS idx_sub_role_value
    ON public.skills_sub_roles_value(id_sub_role);
CREATE INDEX IF NOT EXISTS idx_value_range
    ON public.skills_sub_roles_value(value)
    WHERE value IS NOT NULL;

-- Commento sulla tabella
COMMENT ON TABLE public.skills_sub_roles_value IS
    'Tabella di mapping tra skills e sub_roles con valore numerico (>= 0)';

-- =====================================================
-- FASE 3: MODIFICA TABELLA ESISTENTE
-- =====================================================

-- Verifica esistenza tabella prima di modificarla
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_name = 'extended_tech_skills_roles_descriptions_full'
    ) THEN
        -- Aggiungi colonna Value se non esiste
        IF NOT EXISTS (
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = 'extended_tech_skills_roles_descriptions_full'
            AND column_name = 'Value'
        ) THEN
            ALTER TABLE public.extended_tech_skills_roles_descriptions_full
            ADD COLUMN "Value" FLOAT;

            COMMENT ON COLUMN public.extended_tech_skills_roles_descriptions_full."Value" IS
                'Valore numerico associato alla combinazione skill-role';
        END IF;

        -- Aggiungi colonna Grading se non esiste
        IF NOT EXISTS (
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = 'extended_tech_skills_roles_descriptions_full'
            AND column_name = 'Grading'
        ) THEN
            ALTER TABLE public.extended_tech_skills_roles_descriptions_full
            ADD COLUMN "Grading" INTEGER;

            COMMENT ON COLUMN public.extended_tech_skills_roles_descriptions_full."Grading" IS
                'Grading (0-10) per la combinazione skill-role';
        END IF;
    ELSE
        -- Se la tabella non esiste, la creiamo da zero
        CREATE TABLE public.extended_tech_skills_roles_descriptions_full (
            id SERIAL PRIMARY KEY,
            id_skill INTEGER NOT NULL,
            id_role INTEGER NOT NULL,
            "Skill" TEXT NOT NULL,
            "Role" TEXT NOT NULL,
            "Description_Code" INTEGER,
            "Description" TEXT,
            "Hot_Technology" TEXT,
            "In_Demand" TEXT,
            "NameKnown_Skill" TEXT,
            "Synonyms_Skill" TEXT[],
            "NameKnown_Role" TEXT,
            "Synonyms_Role" TEXT[],
            "Extended_Description" TEXT,
            "Extended_Description_Role" TEXT,
            "Value" FLOAT,
            "Grading" INTEGER
        );
    END IF;
END $$;

-- Aggiungi check constraints (solo se non esistono)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_type = 'CHECK'
        AND table_name = 'extended_tech_skills_roles_descriptions_full'
        AND constraint_name = 'check_grading_extended_range'
    ) THEN
        ALTER TABLE public.extended_tech_skills_roles_descriptions_full
        ADD CONSTRAINT check_grading_extended_range
            CHECK ("Grading" IS NULL OR ("Grading" >= 0 AND "Grading" <= 10));
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_type = 'CHECK'
        AND table_name = 'extended_tech_skills_roles_descriptions_full'
        AND constraint_name = 'check_value_extended_positive'
    ) THEN
        ALTER TABLE public.extended_tech_skills_roles_descriptions_full
        ADD CONSTRAINT check_value_extended_positive
            CHECK ("Value" IS NULL OR "Value" >= 0);
    END IF;
END $$;

-- Crea indici per performance (solo se non esistono)
CREATE INDEX IF NOT EXISTS idx_extended_grading
    ON public.extended_tech_skills_roles_descriptions_full("Grading")
    WHERE "Grading" IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_extended_value
    ON public.extended_tech_skills_roles_descriptions_full("Value")
    WHERE "Value" IS NOT NULL;

-- =====================================================
-- FASE 4: VERIFICA E AGGIUNTA FOREIGN KEYS
-- =====================================================

-- Verifica e aggiungi FK per id_skill
DO $$
BEGIN
    -- Prima verifica che le colonne esistano
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
        AND table_name = 'extended_tech_skills_roles_descriptions_full'
        AND column_name = 'id_skill'
    ) THEN
        -- Poi verifica se la FK esiste già
        IF NOT EXISTS (
            SELECT 1
            FROM information_schema.table_constraints
            WHERE constraint_type = 'FOREIGN KEY'
            AND table_name = 'extended_tech_skills_roles_descriptions_full'
            AND constraint_name = 'fk_extended_skill'
        ) THEN
            ALTER TABLE public.extended_tech_skills_roles_descriptions_full
            ADD CONSTRAINT fk_extended_skill
            FOREIGN KEY (id_skill)
            REFERENCES public.skills(id)
            ON DELETE CASCADE
            ON UPDATE CASCADE;

            RAISE NOTICE 'FK fk_extended_skill aggiunta con successo';
        ELSE
            RAISE NOTICE 'FK fk_extended_skill già esistente';
        END IF;
    ELSE
        RAISE WARNING 'Colonna id_skill non trovata in extended_tech_skills_roles_descriptions_full';
    END IF;
END $$;

-- Verifica e aggiungi FK per id_role
DO $$
BEGIN
    -- Prima verifica che le colonne esistano
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
        AND table_name = 'extended_tech_skills_roles_descriptions_full'
        AND column_name = 'id_role'
    ) THEN
        -- Poi verifica se la FK esiste già
        IF NOT EXISTS (
            SELECT 1
            FROM information_schema.table_constraints
            WHERE constraint_type = 'FOREIGN KEY'
            AND table_name = 'extended_tech_skills_roles_descriptions_full'
            AND constraint_name = 'fk_extended_role'
        ) THEN
            ALTER TABLE public.extended_tech_skills_roles_descriptions_full
            ADD CONSTRAINT fk_extended_role
            FOREIGN KEY (id_role)
            REFERENCES public.roles(id)
            ON DELETE CASCADE
            ON UPDATE CASCADE;

            RAISE NOTICE 'FK fk_extended_role aggiunta con successo';
        ELSE
            RAISE NOTICE 'FK fk_extended_role già esistente';
        END IF;
    ELSE
        RAISE WARNING 'Colonna id_role non trovata in extended_tech_skills_roles_descriptions_full';
    END IF;
END $$;

-- Crea indici per le FK (se non esistono)
CREATE INDEX IF NOT EXISTS idx_extended_id_skill
    ON public.extended_tech_skills_roles_descriptions_full(id_skill);

CREATE INDEX IF NOT EXISTS idx_extended_id_role
    ON public.extended_tech_skills_roles_descriptions_full(id_role);

-- =====================================================
-- FASE 5: VERIFICA FINALE
-- =====================================================

-- Report finale delle modifiche
DO $$
DECLARE
    v_count INTEGER;
    v_message TEXT := '';
BEGIN
    -- Verifica creazione tabelle
    SELECT COUNT(*) INTO v_count
    FROM information_schema.tables
    WHERE table_schema = 'public'
    AND table_name IN ('skills_sub_roles_grading', 'skills_sub_roles_value');

    v_message := v_message || E'\n✓ Tabelle create: ' || v_count || '/2';

    -- Verifica campi aggiunti
    SELECT COUNT(*) INTO v_count
    FROM information_schema.columns
    WHERE table_schema = 'public'
    AND table_name = 'extended_tech_skills_roles_descriptions_full'
    AND column_name IN ('Value', 'Grading');

    v_message := v_message || E'\n✓ Campi aggiunti: ' || v_count || '/2';

    -- Verifica FK
    SELECT COUNT(*) INTO v_count
    FROM information_schema.table_constraints
    WHERE constraint_type = 'FOREIGN KEY'
    AND table_schema = 'public'
    AND (
        (table_name = 'skills_sub_roles_grading' AND constraint_name IN ('fk_skill_grading', 'fk_sub_role_grading'))
        OR
        (table_name = 'skills_sub_roles_value' AND constraint_name IN ('fk_skill_value', 'fk_sub_role_value'))
        OR
        (table_name = 'extended_tech_skills_roles_descriptions_full' AND constraint_name IN ('fk_extended_skill', 'fk_extended_role'))
    );

    v_message := v_message || E'\n✓ Foreign Keys verificate: ' || v_count;

    RAISE NOTICE '%', v_message;
    RAISE NOTICE E'\n========================================';
    RAISE NOTICE 'MIGRAZIONE COMPLETATA CON SUCCESSO!';
    RAISE NOTICE E'========================================\n';
END $$;

-- Commit della transazione
COMMIT;

-- =====================================================
-- OPZIONALE: POPOLAMENTO DATI DI TEST
-- =====================================================
/*
-- Decommentare per inserire dati di esempio

INSERT INTO public.skills_sub_roles_grading (id_skill, id_sub_role, grading)
SELECT
    s.id as id_skill,
    sr.id as id_sub_role,
    FLOOR(RANDOM() * 10 + 1)::INTEGER as grading
FROM
    (SELECT id FROM public.skills ORDER BY RANDOM() LIMIT 5) s
    CROSS JOIN
    (SELECT id FROM public.sub_roles ORDER BY RANDOM() LIMIT 5) sr
ON CONFLICT (id_skill, id_sub_role) DO NOTHING;

INSERT INTO public.skills_sub_roles_value (id_skill, id_sub_role, value)
SELECT
    s.id as id_skill,
    sr.id as id_sub_role,
    ROUND((RANDOM() * 100)::NUMERIC, 2)::FLOAT as value
FROM
    (SELECT id FROM public.skills ORDER BY RANDOM() LIMIT 5) s
    CROSS JOIN
    (SELECT id FROM public.sub_roles ORDER BY RANDOM() LIMIT 5) sr
ON CONFLICT (id_skill, id_sub_role) DO NOTHING;
*/