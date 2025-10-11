# CV Extractor - Database Integration & Lookup Strategy
**Data**: 30 Settembre 2025, 22:00
**Versione**: 1.0
**Parte di**: COMPLETE_CV_EXTRACTOR_SPECIFICATION.md

---

## 🎯 OBIETTIVO

Definire la **strategia di integrazione database** per i dati estratti dal CV, usando **lookup tables** e **relazioni tenant-specific** per mantenere il database **pulito e normalizzato**.

### Principi Fondamentali

1. **Lookup Tables Globali**: Dati condivisi tra tutti i tenant (lingue, certificazioni, skills)
2. **Tenant Isolation**: Ogni tenant ha i propri dati collegati tramite foreign keys
3. **ID References**: Il JSON contiene sempre ID delle lookup tables, non dati duplicati
4. **Auto-Create**: Se un dato non esiste nella lookup table, viene creato automaticamente
5. **Data Integrity**: Foreign keys con CASCADE per consistenza dati

---

## 🗄️ ARCHITETTURA DATABASE

### Schema Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    GLOBAL LOOKUP TABLES                          │
│  (Shared across all tenants - master data)                      │
├─────────────────────────────────────────────────────────────────┤
│  - languages (id, name, iso_code)                               │
│  - language_proficiency_levels (id, level, cefr_code)           │
│  - certifications (id, name, issuer, standard_duration)         │
│  - skills (id, skill_name, skill_type) [ALREADY EXISTS]         │
│  - education_degrees (id, degree_type, level)                   │
│  - industries (id, industry_name, sector)                       │
│  - companies (id, company_name, normalized_name)                │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  TENANT-SPECIFIC TABLES                          │
│  (Data per tenant - linked via tenant_users.id)                 │
├─────────────────────────────────────────────────────────────────┤
│  - tenant_user_languages (employee_id, language_id, level_id)   │
│  - tenant_user_certifications (employee_id, cert_id, ...)       │
│  - tenant_user_education (employee_id, degree_id, ...)          │
│  - tenant_user_work_experience (employee_id, company_id, ...)   │
│  - tenant_user_skills (employee_id, skill_id, proficiency)      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📊 LOOKUP TABLES DETTAGLIATE

### 1. Languages Lookup Table

```sql
-- Global lookup table for all languages
CREATE TABLE IF NOT EXISTS languages (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,           -- e.g., "English", "Italiano"
    iso_code_639_1 VARCHAR(2),                   -- e.g., "en", "it"
    iso_code_639_2 VARCHAR(3),                   -- e.g., "eng", "ita"
    native_name VARCHAR(100),                    -- e.g., "English", "Italiano"
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Proficiency levels (CEFR standard)
CREATE TABLE IF NOT EXISTS language_proficiency_levels (
    id SERIAL PRIMARY KEY,
    level VARCHAR(10) NOT NULL UNIQUE,           -- "A1", "A2", "B1", "B2", "C1", "C2"
    cefr_code VARCHAR(2) NOT NULL,               -- "A1", "A2", etc.
    description TEXT,                            -- "Beginner", "Elementary", etc.
    numeric_value INT NOT NULL,                  -- 1-6 for sorting
    created_at TIMESTAMP DEFAULT NOW()
);

-- Pre-populate CEFR levels
INSERT INTO language_proficiency_levels (level, cefr_code, description, numeric_value) VALUES
    ('A1', 'A1', 'Beginner', 1),
    ('A2', 'A2', 'Elementary', 2),
    ('B1', 'B1', 'Intermediate', 3),
    ('B2', 'B2', 'Upper Intermediate', 4),
    ('C1', 'C1', 'Advanced', 5),
    ('C2', 'C2', 'Proficiency/Native', 6)
ON CONFLICT (level) DO NOTHING;

-- Pre-populate common languages
INSERT INTO languages (name, iso_code_639_1, iso_code_639_2, native_name) VALUES
    ('English', 'en', 'eng', 'English'),
    ('Italian', 'it', 'ita', 'Italiano'),
    ('Spanish', 'es', 'spa', 'Español'),
    ('French', 'fr', 'fra', 'Français'),
    ('German', 'de', 'deu', 'Deutsch'),
    ('Portuguese', 'pt', 'por', 'Português'),
    ('Chinese', 'zh', 'zho', '中文'),
    ('Japanese', 'ja', 'jpn', '日本語'),
    ('Russian', 'ru', 'rus', 'Русский'),
    ('Arabic', 'ar', 'ara', 'العربية')
ON CONFLICT (name) DO NOTHING;
```

### 2. Tenant User Languages Table

```sql
-- Tenant-specific language proficiency
CREATE TABLE IF NOT EXISTS tenant_user_languages (
    id SERIAL PRIMARY KEY,
    tenant_user_id INTEGER NOT NULL REFERENCES tenant_users(id) ON DELETE CASCADE,
    language_id INTEGER NOT NULL REFERENCES languages(id) ON DELETE RESTRICT,

    -- Overall proficiency
    overall_level_id INTEGER REFERENCES language_proficiency_levels(id),
    is_native BOOLEAN DEFAULT FALSE,

    -- Detailed proficiency (optional)
    listening_level_id INTEGER REFERENCES language_proficiency_levels(id),
    reading_level_id INTEGER REFERENCES language_proficiency_levels(id),
    spoken_interaction_level_id INTEGER REFERENCES language_proficiency_levels(id),
    spoken_production_level_id INTEGER REFERENCES language_proficiency_levels(id),
    writing_level_id INTEGER REFERENCES language_proficiency_levels(id),

    -- Additional info
    certifications TEXT[],                       -- e.g., ["IELTS 7.5", "TOEFL 100"]
    notes TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(tenant_user_id, language_id)
);

CREATE INDEX idx_tenant_user_languages_user ON tenant_user_languages(tenant_user_id);
CREATE INDEX idx_tenant_user_languages_lang ON tenant_user_languages(language_id);
```

### 3. Certifications Lookup Table

```sql
-- Global lookup table for certifications
CREATE TABLE IF NOT EXISTS certifications (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    normalized_name VARCHAR(255) NOT NULL UNIQUE,  -- Lowercase, no spaces
    issuing_organization VARCHAR(255),
    category VARCHAR(100),                         -- e.g., "Cloud", "Project Management"
    standard_duration_months INTEGER,              -- Typical validity period
    is_renewable BOOLEAN DEFAULT TRUE,
    description TEXT,
    verification_url_template TEXT,                -- Template for verification URL
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Pre-populate common certifications
INSERT INTO certifications (name, normalized_name, issuing_organization, category, standard_duration_months) VALUES
    ('AWS Certified Solutions Architect', 'aws-certified-solutions-architect', 'Amazon Web Services', 'Cloud', 36),
    ('Professional Scrum Master (PSM I)', 'professional-scrum-master-psm-i', 'Scrum.org', 'Agile', NULL),
    ('PMP - Project Management Professional', 'pmp-project-management-professional', 'PMI', 'Project Management', 36),
    ('CISSP', 'cissp', 'ISC2', 'Security', 36),
    ('Google Cloud Certified', 'google-cloud-certified', 'Google', 'Cloud', 24),
    ('Microsoft Azure Administrator', 'microsoft-azure-administrator', 'Microsoft', 'Cloud', 24),
    ('Certified Kubernetes Administrator', 'certified-kubernetes-administrator', 'CNCF', 'DevOps', 36)
ON CONFLICT (normalized_name) DO NOTHING;

CREATE INDEX idx_certifications_normalized ON certifications(normalized_name);
CREATE INDEX idx_certifications_org ON certifications(issuing_organization);
```

### 4. Tenant User Certifications Table

```sql
-- Tenant-specific certifications
CREATE TABLE IF NOT EXISTS tenant_user_certifications (
    id SERIAL PRIMARY KEY,
    tenant_user_id INTEGER NOT NULL REFERENCES tenant_users(id) ON DELETE CASCADE,
    certification_id INTEGER NOT NULL REFERENCES certifications(id) ON DELETE RESTRICT,

    -- Dates
    issue_date DATE,
    expiration_date DATE,
    is_active BOOLEAN DEFAULT TRUE,

    -- Verification
    credential_id VARCHAR(255),
    credential_url TEXT,

    -- Additional info
    skills_covered TEXT[],
    score VARCHAR(50),                             -- e.g., "95%", "Pass with Distinction"
    notes TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(tenant_user_id, certification_id, issue_date)
);

CREATE INDEX idx_tenant_user_cert_user ON tenant_user_certifications(tenant_user_id);
CREATE INDEX idx_tenant_user_cert_cert ON tenant_user_certifications(certification_id);
CREATE INDEX idx_tenant_user_cert_active ON tenant_user_certifications(tenant_user_id, is_active);
```

### 5. Education Degrees Lookup Table

```sql
-- Global lookup for education degree types
CREATE TABLE IF NOT EXISTS education_degrees (
    id SERIAL PRIMARY KEY,
    degree_type VARCHAR(100) NOT NULL UNIQUE,    -- e.g., "Bachelor", "Master", "PhD"
    degree_level INTEGER NOT NULL,               -- 1=High School, 2=Bachelor, 3=Master, 4=PhD
    italian_equivalent VARCHAR(100),             -- e.g., "Laurea Triennale", "Laurea Magistrale"
    description TEXT,
    typical_duration_years INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Pre-populate degree types
INSERT INTO education_degrees (degree_type, degree_level, italian_equivalent, typical_duration_years) VALUES
    ('High School Diploma', 1, 'Diploma di Maturità', 5),
    ('Bachelor', 2, 'Laurea Triennale', 3),
    ('Master', 3, 'Laurea Magistrale', 2),
    ('PhD', 4, 'Dottorato di Ricerca', 3),
    ('Professional Diploma', 2, 'Diploma Professionale', 2),
    ('Certificate', 1, 'Certificato', 1)
ON CONFLICT (degree_type) DO NOTHING;
```

### 6. Tenant User Education Table

```sql
-- Tenant-specific education entries
CREATE TABLE IF NOT EXISTS tenant_user_education (
    id SERIAL PRIMARY KEY,
    tenant_user_id INTEGER NOT NULL REFERENCES tenant_users(id) ON DELETE CASCADE,
    degree_id INTEGER REFERENCES education_degrees(id) ON DELETE RESTRICT,

    -- Degree info
    degree_title VARCHAR(255) NOT NULL,          -- e.g., "Computer Science"
    field_of_study VARCHAR(255),
    institution_name VARCHAR(255) NOT NULL,
    institution_location VARCHAR(255),

    -- Dates
    start_date DATE,
    end_date DATE,
    is_current BOOLEAN DEFAULT FALSE,

    -- Grade
    final_grade VARCHAR(50),                     -- e.g., "110/110 cum laude", "3.8/4.0"
    grade_system VARCHAR(50),                    -- e.g., "Italian", "GPA"

    -- Additional info
    thesis_title TEXT,
    relevant_courses TEXT[],
    honors_awards TEXT[],
    skills_acquired TEXT[],
    description TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_tenant_user_education_user ON tenant_user_education(tenant_user_id);
CREATE INDEX idx_tenant_user_education_degree ON tenant_user_education(degree_id);
```

### 7. Companies Lookup Table

```sql
-- Global lookup for companies (normalized)
CREATE TABLE IF NOT EXISTS companies (
    id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    normalized_name VARCHAR(255) NOT NULL UNIQUE,

    -- Company info
    industry VARCHAR(100),
    company_size VARCHAR(50),                    -- e.g., "50-200", "1000+"
    location VARCHAR(255),
    website VARCHAR(255),
    linkedin_url VARCHAR(255),

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_companies_normalized ON companies(normalized_name);
CREATE INDEX idx_companies_industry ON companies(industry);
```

### 8. Tenant User Work Experience Table

```sql
-- Tenant-specific work experiences
CREATE TABLE IF NOT EXISTS tenant_user_work_experiences (
    id SERIAL PRIMARY KEY,
    tenant_user_id INTEGER NOT NULL REFERENCES tenant_users(id) ON DELETE CASCADE,
    company_id INTEGER REFERENCES companies(id) ON DELETE RESTRICT,

    -- Position info
    position_title VARCHAR(255) NOT NULL,
    seniority_level VARCHAR(50),                 -- junior, middle, senior, lead
    contract_type VARCHAR(50),                   -- dipendente, freelance, consulente
    department VARCHAR(100),

    -- Dates
    start_date DATE NOT NULL,
    end_date DATE,
    is_current BOOLEAN DEFAULT FALSE,
    duration_months INTEGER,

    -- Project info
    project_name VARCHAR(255),
    project_description TEXT,
    project_industry VARCHAR(100),
    client_name VARCHAR(255),
    team_size INTEGER,
    role_in_team VARCHAR(100),

    -- Details
    responsibilities TEXT[],
    achievements TEXT[],
    technologies_used TEXT[],
    methodologies TEXT[],

    -- Full JSON for complex data
    raw_data JSONB,

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_tenant_user_work_exp_user ON tenant_user_work_experiences(tenant_user_id);
CREATE INDEX idx_tenant_user_work_exp_company ON tenant_user_work_experiences(company_id);
CREATE INDEX idx_tenant_user_work_exp_dates ON tenant_user_work_experiences(start_date, end_date);
```

---

## 🔄 DATA FLOW: From CV to Database

### Step-by-Step Process

```
┌─────────────────────────────────────────────────────────────────┐
│  STEP 1: CV EXTRACTION (BE_py)                                  │
│  - Extract all information from CV text                          │
│  - Return structured JSON with raw data (names, not IDs)         │
├─────────────────────────────────────────────────────────────────┤
│  Output: CompleteCVData (JSON)                                  │
│  {                                                               │
│    "languages": [                                                │
│      {"language": "English", "level": "B2", ...}                 │
│    ],                                                            │
│    "certifications": [                                           │
│      {"name": "AWS Certified", "issuer": "AWS", ...}             │
│    ]                                                             │
│  }                                                               │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│  STEP 2: LOOKUP & NORMALIZATION (BE_nodejs)                     │
│  - For each extracted entity, search in lookup table             │
│  - If found: use existing ID                                     │
│  - If NOT found: create new entry, get new ID                    │
├─────────────────────────────────────────────────────────────────┤
│  Process per entity type:                                        │
│                                                                  │
│  A) LANGUAGES                                                    │
│     1. Extract language name: "English"                          │
│     2. Normalize: "english" (lowercase)                          │
│     3. Query: SELECT id FROM languages WHERE                     │
│                LOWER(name) = 'english'                           │
│     4. If found → use ID                                         │
│     5. If NOT found → INSERT INTO languages(name)                │
│                       VALUES ('English') RETURNING id            │
│     6. Store: language_id = X                                    │
│                                                                  │
│  B) LANGUAGE LEVELS                                              │
│     1. Extract CEFR level: "B2"                                  │
│     2. Query: SELECT id FROM language_proficiency_levels         │
│               WHERE level = 'B2'                                 │
│     3. Use ID (should always exist - pre-populated)              │
│     4. Store: overall_level_id = Y                               │
│                                                                  │
│  C) CERTIFICATIONS                                               │
│     1. Extract cert name: "AWS Certified Solutions Architect"    │
│     2. Normalize: "aws-certified-solutions-architect"            │
│     3. Query: SELECT id FROM certifications WHERE                │
│               normalized_name = 'aws-certified...'               │
│     4. If found → use ID                                         │
│     5. If NOT found → INSERT INTO certifications(...)            │
│     6. Store: certification_id = Z                               │
│                                                                  │
│  D) COMPANIES                                                    │
│     1. Extract company: "Nexa Data SRL"                          │
│     2. Normalize: "nexadatasrl"                                  │
│     3. Query: SELECT id FROM companies WHERE                     │
│               normalized_name = 'nexadatasrl'                    │
│     4. If found → use ID                                         │
│     5. If NOT found → INSERT INTO companies(...)                 │
│     6. Store: company_id = W                                     │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│  STEP 3: TENANT DATA INSERTION (BE_nodejs)                      │
│  - Insert tenant-specific records with foreign keys              │
│  - Link everything to tenant_user_id                             │
├─────────────────────────────────────────────────────────────────┤
│  INSERT INTO tenant_user_languages (                             │
│    tenant_user_id,           -- from request                     │
│    language_id,              -- from Step 2A                     │
│    overall_level_id,         -- from Step 2B                     │
│    is_native,                                                    │
│    certifications,                                               │
│    notes                                                         │
│  ) VALUES (                                                      │
│    123,                      -- employee ID                      │
│    X,                        -- language ID (English)            │
│    Y,                        -- level ID (B2)                    │
│    false,                                                        │
│    ARRAY['IELTS 7.5'],                                           │
│    'Business English'                                            │
│  );                                                              │
│                                                                  │
│  INSERT INTO tenant_user_certifications (                        │
│    tenant_user_id, certification_id, issue_date, ...             │
│  ) VALUES (123, Z, '2022-03-15', ...);                           │
│                                                                  │
│  INSERT INTO tenant_user_work_experiences (                      │
│    tenant_user_id, company_id, position_title, ...               │
│  ) VALUES (123, W, 'Frontend Developer', ...);                   │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│  STEP 4: ENHANCED JSON RESPONSE                                 │
│  - Return JSON with BOTH names and IDs                           │
│  - Client can display names, use IDs for queries                 │
├─────────────────────────────────────────────────────────────────┤
│  {                                                               │
│    "languages": [                                                │
│      {                                                           │
│        "id": 1,                      // tenant_user_languages.id │
│        "language_id": X,             // languages.id             │
│        "language_name": "English",   // for display              │
│        "level_id": Y,                // proficiency_levels.id    │
│        "level_code": "B2",           // for display              │
│        "is_native": false                                        │
│      }                                                           │
│    ],                                                            │
│    "certifications": [                                           │
│      {                                                           │
│        "id": 5,                      // tenant_user_cert.id      │
│        "certification_id": Z,        // certifications.id        │
│        "certification_name": "AWS...", // for display            │
│        "issuer": "AWS",                                          │
│        "issue_date": "2022-03-15"                                │
│      }                                                           │
│    ]                                                             │
│  }                                                               │
└─────────────────────────────────────────────────────────────────┘
```

---

## 💻 IMPLEMENTATION: BE_nodejs Service

### File: `src/services/cvDataNormalizationService.js`

```javascript
// BE_nodejs/src/services/cvDataNormalizationService.js

const prisma = require('../config/database');

/**
 * Service for normalizing CV extracted data with database lookups
 */
class CVDataNormalizationService {

  /**
   * Normalize string for lookup (lowercase, no spaces, no special chars)
   */
  static normalize(str) {
    return str
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '')
      .trim();
  }

  /**
   * Find or create language in lookup table
   * @param {string} languageName - e.g., "English", "Italiano"
   * @returns {Promise<number>} language_id
   */
  static async findOrCreateLanguage(languageName) {
    const normalized = languageName.toLowerCase().trim();

    // Try to find existing
    let language = await prisma.languages.findFirst({
      where: {
        name: {
          equals: languageName,
          mode: 'insensitive'
        }
      }
    });

    // Create if not found
    if (!language) {
      console.log(`📝 Creating new language: ${languageName}`);
      language = await prisma.languages.create({
        data: {
          name: languageName,
          iso_code_639_1: this._inferIsoCode(languageName),
          native_name: languageName
        }
      });
    }

    return language.id;
  }

  /**
   * Find language proficiency level by CEFR code
   * @param {string} cefrLevel - e.g., "B2", "C1"
   * @returns {Promise<number>} level_id
   */
  static async findLanguageLevel(cefrLevel) {
    const level = await prisma.language_proficiency_levels.findUnique({
      where: { level: cefrLevel }
    });

    if (!level) {
      throw new Error(`Invalid CEFR level: ${cefrLevel}`);
    }

    return level.id;
  }

  /**
   * Find or create certification
   * @param {Object} certData - {name, issuing_organization, category}
   * @returns {Promise<number>} certification_id
   */
  static async findOrCreateCertification(certData) {
    const { name, issuing_organization, category } = certData;
    const normalized = this.normalize(name);

    // Try to find existing
    let cert = await prisma.certifications.findUnique({
      where: { normalized_name: normalized }
    });

    // Create if not found
    if (!cert) {
      console.log(`📝 Creating new certification: ${name}`);
      cert = await prisma.certifications.create({
        data: {
          name,
          normalized_name: normalized,
          issuing_organization,
          category: category || 'General',
          is_renewable: true
        }
      });
    }

    return cert.id;
  }

  /**
   * Find or create education degree
   * @param {string} degreeType - e.g., "Bachelor", "Laurea Magistrale"
   * @returns {Promise<number>} degree_id
   */
  static async findOrCreateDegree(degreeType) {
    // Try to find by exact match or Italian equivalent
    let degree = await prisma.education_degrees.findFirst({
      where: {
        OR: [
          { degree_type: { equals: degreeType, mode: 'insensitive' } },
          { italian_equivalent: { equals: degreeType, mode: 'insensitive' } }
        ]
      }
    });

    // Create if not found
    if (!degree) {
      console.log(`📝 Creating new degree type: ${degreeType}`);
      degree = await prisma.education_degrees.create({
        data: {
          degree_type: degreeType,
          degree_level: this._inferDegreeLevel(degreeType),
          italian_equivalent: degreeType
        }
      });
    }

    return degree.id;
  }

  /**
   * Find or create company
   * @param {Object} companyData - {name, location, industry}
   * @returns {Promise<number>} company_id
   */
  static async findOrCreateCompany(companyData) {
    const { name, location, industry, company_size } = companyData;
    const normalized = this.normalize(name);

    // Try to find existing
    let company = await prisma.companies.findUnique({
      where: { normalized_name: normalized }
    });

    // Create if not found
    if (!company) {
      console.log(`📝 Creating new company: ${name}`);
      company = await prisma.companies.create({
        data: {
          company_name: name,
          normalized_name: normalized,
          location,
          industry,
          company_size
        }
      });
    }

    return company.id;
  }

  /**
   * Save language proficiency for tenant user
   * @param {number} tenantUserId
   * @param {Object} langData - extracted language data
   * @returns {Promise<Object>} saved record with IDs
   */
  static async saveTenantUserLanguage(tenantUserId, langData) {
    const {
      language,
      level,
      is_native,
      proficiency,
      certifications,
      notes
    } = langData;

    // Step 1: Get language ID
    const languageId = await this.findOrCreateLanguage(language);

    // Step 2: Get overall level ID
    const overallLevelId = await this.findLanguageLevel(level);

    // Step 3: Get detailed proficiency level IDs (if provided)
    let listeningLevelId, readingLevelId, spokenInteractionLevelId,
        spokenProductionLevelId, writingLevelId;

    if (proficiency) {
      listeningLevelId = await this.findLanguageLevel(proficiency.listening);
      readingLevelId = await this.findLanguageLevel(proficiency.reading);
      spokenInteractionLevelId = await this.findLanguageLevel(proficiency.spoken_interaction);
      spokenProductionLevelId = await this.findLanguageLevel(proficiency.spoken_production);
      writingLevelId = await this.findLanguageLevel(proficiency.writing);
    }

    // Step 4: Insert tenant-specific record
    const record = await prisma.tenant_user_languages.upsert({
      where: {
        tenant_user_id_language_id: {
          tenant_user_id: tenantUserId,
          language_id: languageId
        }
      },
      update: {
        overall_level_id: overallLevelId,
        is_native,
        listening_level_id: listeningLevelId,
        reading_level_id: readingLevelId,
        spoken_interaction_level_id: spokenInteractionLevelId,
        spoken_production_level_id: spokenProductionLevelId,
        writing_level_id: writingLevelId,
        certifications: certifications || [],
        notes,
        updated_at: new Date()
      },
      create: {
        tenant_user_id: tenantUserId,
        language_id: languageId,
        overall_level_id: overallLevelId,
        is_native,
        listening_level_id: listeningLevelId,
        reading_level_id: readingLevelId,
        spoken_interaction_level_id: spokenInteractionLevelId,
        spoken_production_level_id: spokenProductionLevelId,
        writing_level_id: writingLevelId,
        certifications: certifications || [],
        notes
      },
      include: {
        language: true,
        overall_level: true
      }
    });

    // Return with IDs and names for response
    return {
      id: record.id,
      language_id: languageId,
      language_name: record.language.name,
      level_id: overallLevelId,
      level_code: record.overall_level.level,
      is_native
    };
  }

  /**
   * Save certification for tenant user
   */
  static async saveTenantUserCertification(tenantUserId, certData) {
    const {
      name,
      issuing_organization,
      issue_date,
      expiration_date,
      credential_id,
      credential_url,
      skills_covered
    } = certData;

    // Step 1: Get certification ID
    const certificationId = await this.findOrCreateCertification({
      name,
      issuing_organization
    });

    // Step 2: Insert tenant-specific record
    const record = await prisma.tenant_user_certifications.create({
      data: {
        tenant_user_id: tenantUserId,
        certification_id: certificationId,
        issue_date: issue_date ? new Date(issue_date) : null,
        expiration_date: expiration_date ? new Date(expiration_date) : null,
        is_active: !expiration_date || new Date(expiration_date) > new Date(),
        credential_id,
        credential_url,
        skills_covered: skills_covered || []
      },
      include: {
        certification: true
      }
    });

    return {
      id: record.id,
      certification_id: certificationId,
      certification_name: record.certification.name,
      issuer: record.certification.issuing_organization,
      issue_date: record.issue_date,
      is_active: record.is_active
    };
  }

  /**
   * Save education entry for tenant user
   */
  static async saveTenantUserEducation(tenantUserId, eduData) {
    const {
      degree_type,
      degree_title,
      field_of_study,
      institution_name,
      institution_location,
      start_date,
      end_date,
      final_grade,
      thesis_title,
      relevant_courses,
      honors_awards,
      skills_acquired
    } = eduData;

    // Step 1: Get degree ID
    const degreeId = await this.findOrCreateDegree(degree_type);

    // Step 2: Insert tenant-specific record
    const record = await prisma.tenant_user_education.create({
      data: {
        tenant_user_id: tenantUserId,
        degree_id: degreeId,
        degree_title,
        field_of_study,
        institution_name,
        institution_location,
        start_date: start_date ? new Date(start_date) : null,
        end_date: end_date ? new Date(end_date) : null,
        is_current: !end_date,
        final_grade,
        thesis_title,
        relevant_courses: relevant_courses || [],
        honors_awards: honors_awards || [],
        skills_acquired: skills_acquired || []
      },
      include: {
        degree: true
      }
    });

    return {
      id: record.id,
      degree_id: degreeId,
      degree_type: record.degree.degree_type,
      degree_title: record.degree_title,
      institution: record.institution_name
    };
  }

  /**
   * Save work experience for tenant user
   */
  static async saveTenantUserWorkExperience(tenantUserId, expData) {
    const {
      company,
      position,
      period,
      project,
      responsibilities,
      achievements,
      technologies_used
    } = expData;

    // Step 1: Get company ID
    const companyId = await this.findOrCreateCompany({
      name: company.name,
      location: company.location,
      industry: company.industry,
      company_size: company.size
    });

    // Step 2: Insert tenant-specific record
    const record = await prisma.tenant_user_work_experiences.create({
      data: {
        tenant_user_id: tenantUserId,
        company_id: companyId,
        position_title: position.title,
        seniority_level: position.level,
        contract_type: position.type,
        start_date: new Date(period.start_date),
        end_date: period.end_date ? new Date(period.end_date) : null,
        is_current: period.is_current,
        duration_months: period.duration_months,
        project_name: project?.name,
        project_description: project?.description,
        project_industry: project?.industry,
        client_name: project?.client,
        team_size: project?.team_size,
        role_in_team: project?.role_in_team,
        responsibilities: responsibilities || [],
        achievements: achievements || [],
        technologies_used: technologies_used || [],
        raw_data: expData // Store full JSON
      },
      include: {
        company: true
      }
    });

    return {
      id: record.id,
      company_id: companyId,
      company_name: record.company.company_name,
      position: record.position_title,
      start_date: record.start_date
    };
  }

  // Helper methods
  static _inferIsoCode(languageName) {
    const mapping = {
      'english': 'en', 'italiano': 'it', 'italian': 'it',
      'spanish': 'es', 'français': 'fr', 'french': 'fr',
      'deutsch': 'de', 'german': 'de', 'português': 'pt'
    };
    return mapping[languageName.toLowerCase()] || null;
  }

  static _inferDegreeLevel(degreeType) {
    const lower = degreeType.toLowerCase();
    if (lower.includes('phd') || lower.includes('dottorato')) return 4;
    if (lower.includes('master') || lower.includes('magistrale')) return 3;
    if (lower.includes('bachelor') || lower.includes('triennale')) return 2;
    return 1;
  }
}

module.exports = CVDataNormalizationService;
```

---

## 🔧 USAGE EXAMPLE

### In `pythonIntegrationService.js`:

```javascript
const CVDataNormalizationService = require('./cvDataNormalizationService');

async function saveTenantUserCompleteProfile(employeeId, cvData) {
  console.log(`💾 Saving complete profile for employee ${employeeId}`);

  await prisma.$transaction(async (tx) => {

    // 1. Save languages with lookup
    if (cvData.languages && cvData.languages.languages) {
      console.log(`📚 Processing ${cvData.languages.languages.length} languages...`);

      for (const lang of cvData.languages.languages) {
        const saved = await CVDataNormalizationService.saveTenantUserLanguage(
          employeeId,
          lang
        );
        console.log(`  ✅ Saved language: ${saved.language_name} (${saved.level_code})`);
      }
    }

    // 2. Save certifications with lookup
    if (cvData.certifications && cvData.certifications.certifications) {
      console.log(`🏆 Processing ${cvData.certifications.certifications.length} certifications...`);

      for (const cert of cvData.certifications.certifications) {
        const saved = await CVDataNormalizationService.saveTenantUserCertification(
          employeeId,
          cert
        );
        console.log(`  ✅ Saved certification: ${saved.certification_name}`);
      }
    }

    // 3. Save education with lookup
    if (cvData.education && cvData.education.education) {
      console.log(`🎓 Processing ${cvData.education.education.length} education entries...`);

      for (const edu of cvData.education.education) {
        const saved = await CVDataNormalizationService.saveTenantUserEducation(
          employeeId,
          edu
        );
        console.log(`  ✅ Saved education: ${saved.degree_type} at ${saved.institution}`);
      }
    }

    // 4. Save work experiences with lookup
    if (cvData.work_experience && cvData.work_experience.experiences) {
      console.log(`💼 Processing ${cvData.work_experience.experiences.length} work experiences...`);

      for (const exp of cvData.work_experience.experiences) {
        const saved = await CVDataNormalizationService.saveTenantUserWorkExperience(
          employeeId,
          exp
        );
        console.log(`  ✅ Saved experience: ${saved.position} at ${saved.company_name}`);
      }
    }

    console.log(`✅ Complete profile saved for employee ${employeeId}`);
  });
}
```

---

## ✅ BENEFITS OF THIS APPROACH

### 1. **Data Normalization**
- No duplicate companies, languages, certifications in DB
- Consistent naming across all tenants
- Easy to query and aggregate

### 2. **Tenant Isolation**
- Each tenant has own data linked via foreign keys
- Deleting tenant cascades to remove all their data
- No cross-tenant data leakage

### 3. **Performance**
- Indexed lookups are fast
- Foreign keys ensure referential integrity
- Efficient queries with JOINs

### 4. **Scalability**
- Lookup tables grow slowly (limited set of languages, certs)
- Tenant tables grow linearly with users
- Easy to shard by tenant_id

### 5. **Maintenance**
- Update lookup table once, affects all tenants
- Easy to add new languages, certifications
- Clean data migration paths

---

**Fine Documento Database Integration**
*Versione 1.0 - 30 Settembre 2025, 22:00*
*Pronto per integrazione in specifica completa*
