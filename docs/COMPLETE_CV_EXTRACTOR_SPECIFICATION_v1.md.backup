# Complete CV Extractor - Specifica Tecnica Completa
**Data**: 30 Settembre 2025, 18:45
**Versione**: 2.0 - COMPLETE
**Autore**: Specifica completa per estrazione TUTTE le informazioni dal CV

---

## 📋 OBIETTIVO

Creare una **classe Python** che estrae **TUTTE LE INFORMAZIONI** presenti in un CV e le struttura in formato JSON dettagliato, **senza perdere nessuna informazione**.

### Principio Fondamentale
**NESSUNA INFORMAZIONE DEVE ESSERE PERSA**

Se una informazione non si adatta ad una struttura definita, va salvata in un campo JSON generico.

---

## 🗂️ SEZIONI CV DA ESTRARRE

### 1. **INFORMAZIONI PERSONALI** (Personal Information)
```json
{
  "personal_info": {
    "full_name": "Fabio Valentini",
    "birth_date": "1985-03-15",
    "birth_place": "Roma, Italia",
    "nationality": "Italiana",
    "address": {
      "street": "Via Roma 123",
      "city": "Roma",
      "postal_code": "00100",
      "country": "Italia"
    },
    "contacts": {
      "email": "fabio.valentini@email.com",
      "phone": "+39 333 1234567",
      "mobile": "+39 333 1234567",
      "linkedin": "linkedin.com/in/fabiovalentini",
      "github": "github.com/fvalentini",
      "website": "www.fabiovalentini.it",
      "other_contacts": []
    },
    "photo_url": null,
    "driving_license": ["B"],
    "marital_status": null,
    "gender": "M"
  }
}
```

### 2. **ISTRUZIONE E FORMAZIONE** (Education)
```json
{
  "education": [
    {
      "id": "edu_001",
      "degree_type": "Laurea Magistrale",
      "degree_title": "Ingegneria Informatica",
      "institution": {
        "name": "La Sapienza di Roma",
        "location": "Roma, Italia",
        "type": "Università"
      },
      "field_of_study": "Computer Science / Engineering",
      "period": {
        "start_date": "2008-09",
        "end_date": "2014-07",
        "duration_years": 6
      },
      "final_grade": "110/110 con lode",
      "thesis_title": "Sviluppo di un sistema di...",
      "relevant_courses": [
        "Algoritmi e Strutture Dati",
        "Database",
        "Programmazione Web"
      ],
      "honors_awards": ["Lode"],
      "description": "Percorso di studi focalizzato su...",
      "skills_acquired": ["Java", "C++", "Database Design"]
    },
    {
      "id": "edu_002",
      "degree_type": "Diploma di Maturità",
      "degree_title": "Diploma di Maturità Scientifica",
      "institution": {
        "name": "Liceo Bertrand Russell",
        "location": "Roma, Italia",
        "type": "Scuola Superiore"
      },
      "field_of_study": "Scienze",
      "period": {
        "start_date": "2003-09",
        "end_date": "2008-07",
        "duration_years": 5
      },
      "final_grade": "87/100",
      "thesis_title": null,
      "relevant_courses": [],
      "honors_awards": [],
      "description": null,
      "skills_acquired": []
    }
  ]
}
```

### 3. **ESPERIENZA LAVORATIVA** (Work Experience)
*(Come già specificato nel documento precedente, ma con aggiunta di stage)*

```json
{
  "work_experience": [
    {
      "id": "exp_001",
      "company": {
        "name": "Nexa Data SRL",
        "location": "Roma, Italia",
        "industry": "IT Consulting",
        "size": "50-200 employees",
        "website": null
      },
      "position": {
        "title": "Front End Developer / Team Leader",
        "level": "senior",
        "type": "dipendente",
        "department": "Engineering"
      },
      "period": {
        "start_date": "2022-12",
        "end_date": "2023-04",
        "is_current": false,
        "duration_months": 5
      },
      "project": {
        "name": "Stellantis Autonomous Driving Portal",
        "description": "Sviluppo interfaccia grafica portale guida automatica...",
        "industry": "Automotive",
        "client": "Stellantis",
        "team_size": 4,
        "role_in_team": "Team Leader + Frontend Developer",
        "methodologies": ["Agile", "Scrum"]
      },
      "responsibilities": [
        "Sviluppo parte grafica portale con Angular 15",
        "Integrazione librerie geolocalizzazione (Mapbox, HERE)",
        "Coordinamento 2 risorse junior frontend"
      ],
      "achievements": [
        "Completamento progetto nei tempi previsti",
        "Gestione team junior con successo"
      ],
      "skills": {
        "technologies": ["Angular 15", "Mapbox", "HERE Maps"],
        "languages": ["TypeScript", "JavaScript", "HTML", "CSS"],
        "frameworks": ["Angular"],
        "tools": ["Git", "npm", "VS Code"],
        "databases": [],
        "methodologies": ["Agile", "Scrum"],
        "soft_skills": ["Team Leadership", "Mentoring"]
      },
      "context": {
        "reason_for_leaving": null,
        "employment_type": "full-time",
        "contract_type": "dipendente",
        "is_internship": false,
        "is_freelance": false,
        "notes": "Prima esperienza con responsabilità team leadership"
      }
    },
    {
      "id": "exp_007",
      "company": {
        "name": "Objectway",
        "location": "Roma, Italia",
        "industry": "Finance Software",
        "size": null,
        "website": null
      },
      "position": {
        "title": "Stagista",
        "level": "intern",
        "type": "stagista",
        "department": "Engineering"
      },
      "period": {
        "start_date": "2014-11",
        "end_date": "2015-02",
        "is_current": false,
        "duration_months": 4
      },
      "project": {
        "name": "Stage Formativo",
        "description": "Percorso formazione tecnologie Java, Spring, Hibernate...",
        "industry": "Finance",
        "client": null,
        "team_size": null,
        "role_in_team": "Stagista",
        "methodologies": []
      },
      "responsibilities": [],
      "achievements": [],
      "skills": {
        "technologies": [
          "Java", "Spring", "Hibernate", "Struts", "Oracle 10g"
        ],
        "languages": ["Java", "SQL", "JavaScript"],
        "frameworks": ["Spring", "Hibernate", "Struts"],
        "tools": ["Eclipse", "Maven", "SVN", "Tortoise"],
        "databases": ["Oracle 10g"],
        "methodologies": ["MVC", "DAO Pattern"],
        "soft_skills": []
      },
      "training_received": [
        "Java OOP, Exceptions, Collections, Threads, JDBC",
        "Java Web: Servlet, JSP, JSTL, JavaBeans, Listeners, Filters",
        "Struts framework",
        "Spring: IoC, DI, AOP",
        "Hibernate: ORM, HQL, Criteria",
        "Frontend: JavaScript, jQuery, AngularJS, Ajax, HTML, CSS",
        "Web Services: REST, SOAP",
        "Tools: Maven, SVN, Eclipse debugging"
      ],
      "context": {
        "reason_for_leaving": "Fine stage",
        "employment_type": "internship",
        "contract_type": "stage",
        "is_internship": true,
        "is_freelance": false,
        "notes": "Progetto simulazione database HR Oracle"
      }
    }
  ]
}
```

### 4. **COMPETENZE LINGUISTICHE** (Languages)
```json
{
  "languages": [
    {
      "language": "Italiano",
      "is_native": true,
      "level": "C2",
      "certifications": [],
      "proficiency": {
        "listening": "C2",
        "reading": "C2",
        "spoken_interaction": "C2",
        "spoken_production": "C2",
        "writing": "C2"
      },
      "notes": "Lingua madre"
    },
    {
      "language": "Inglese",
      "is_native": false,
      "level": "B2",
      "certifications": [],
      "proficiency": {
        "listening": "B2",
        "reading": "C1",
        "spoken_interaction": "B2",
        "spoken_production": "B2",
        "writing": "B2"
      },
      "notes": "Livello intermedio-avanzato"
    }
  ],
  "language_framework_reference": "Common European Framework (CEFR): A1-A2 (Elementary), B1-B2 (Intermediate), C1-C2 (Advanced)"
}
```

### 5. **COMPETENZE TECNICHE** (Technical Skills)
```json
{
  "technical_skills": {
    "programming_languages": [
      {
        "name": "JavaScript",
        "level": "expert",
        "years_of_experience": 10,
        "last_used": "2023-04",
        "proficiency_level": "advanced",
        "projects_count": 15
      },
      {
        "name": "TypeScript",
        "level": "expert",
        "years_of_experience": 8,
        "last_used": "2023-04",
        "proficiency_level": "advanced",
        "projects_count": 12
      },
      {
        "name": "Java",
        "level": "intermediate",
        "years_of_experience": 3,
        "last_used": "2018-12",
        "proficiency_level": "intermediate",
        "projects_count": 2
      }
    ],
    "frameworks_libraries": [
      {
        "name": "Angular",
        "category": "Frontend Framework",
        "versions": ["4", "5", "6", "10", "15", "16", "17", "18"],
        "level": "expert",
        "years_of_experience": 8,
        "last_used": "2023-04"
      },
      {
        "name": "React",
        "category": "Frontend Framework",
        "versions": ["16", "17", "18"],
        "level": "advanced",
        "years_of_experience": 3,
        "last_used": "2022-11"
      },
      {
        "name": "Spring",
        "category": "Backend Framework",
        "versions": [],
        "level": "intermediate",
        "years_of_experience": 1,
        "last_used": "2015-02"
      }
    ],
    "tools_technologies": [
      {
        "name": "Git",
        "category": "Version Control",
        "level": "advanced",
        "years_of_experience": 8
      },
      {
        "name": "Docker",
        "category": "DevOps",
        "level": "intermediate",
        "years_of_experience": 2
      },
      {
        "name": "Jira",
        "category": "Project Management",
        "level": "advanced",
        "years_of_experience": 5
      }
    ],
    "databases": [
      {
        "name": "Oracle 10g",
        "type": "Relational",
        "level": "intermediate",
        "skills": ["SQL", "PL/SQL"]
      },
      {
        "name": "MySQL",
        "type": "Relational",
        "level": "basic",
        "skills": ["SQL"]
      }
    ],
    "methodologies": [
      {
        "name": "Agile",
        "experience_years": 8,
        "roles": ["Developer", "Team Leader"]
      },
      {
        "name": "Scrum",
        "experience_years": 8,
        "roles": ["Developer", "Scrum Master"]
      },
      {
        "name": "Test Driven Development (TDD)",
        "experience_years": 3,
        "roles": ["Developer"]
      }
    ],
    "design_patterns": [
      "MVC",
      "DAO",
      "Dependency Injection",
      "Observer Pattern"
    ],
    "other_technical_skills": [
      {
        "name": "RESTful API Design",
        "level": "advanced"
      },
      {
        "name": "Responsive Web Design",
        "level": "expert"
      },
      {
        "name": "Cross-browser Compatibility",
        "level": "advanced"
      }
    ]
  }
}
```

### 6. **COMPETENZE TRASVERSALI** (Soft Skills)
```json
{
  "soft_skills": [
    {
      "skill": "Team Leadership",
      "level": "advanced",
      "evidences": [
        "Coordinamento 2 junior developers in Nexa Data",
        "Formazione nuovi membri team in Objectway"
      ],
      "acquired_in": ["exp_001", "exp_006"]
    },
    {
      "skill": "Problem Solving",
      "level": "advanced",
      "evidences": [
        "Risoluzione problemi tecnici complessi",
        "Debug e troubleshooting sistemi"
      ],
      "acquired_in": ["exp_002", "exp_003", "exp_004"]
    },
    {
      "skill": "Communication",
      "level": "advanced",
      "evidences": [
        "Collaborazione con team backend",
        "Revisione analisi funzionale",
        "Supporto utenti helpdesk"
      ],
      "acquired_in": ["exp_004", "exp_008", "exp_009"]
    },
    {
      "skill": "Mentoring",
      "level": "intermediate",
      "evidences": [
        "Formazione stagisti su HTML e TypeScript",
        "Coordinamento risorse junior"
      ],
      "acquired_in": ["exp_001", "exp_006"]
    },
    {
      "skill": "Adaptability",
      "level": "advanced",
      "evidences": [
        "Lavoro su progetti diversi (automotive, finance, healthcare)",
        "Apprendimento rapido nuove tecnologie"
      ],
      "acquired_in": ["all_experiences"]
    }
  ]
}
```

### 7. **CERTIFICAZIONI** (Certifications)
```json
{
  "certifications": [
    {
      "id": "cert_001",
      "name": "AWS Certified Solutions Architect",
      "issuing_organization": "Amazon Web Services",
      "issue_date": "2022-03",
      "expiration_date": "2025-03",
      "credential_id": "AWS-SAA-12345",
      "credential_url": "aws.amazon.com/verification/12345",
      "status": "active",
      "skills_covered": ["AWS", "Cloud Architecture", "EC2", "S3", "Lambda"],
      "description": "Certification for designing distributed systems on AWS"
    },
    {
      "id": "cert_002",
      "name": "Professional Scrum Master I (PSM I)",
      "issuing_organization": "Scrum.org",
      "issue_date": "2021-06",
      "expiration_date": null,
      "credential_id": "PSM-54321",
      "credential_url": "scrum.org/certificates/54321",
      "status": "active",
      "skills_covered": ["Scrum", "Agile", "Team Management"],
      "description": "Certification for Scrum Master fundamentals"
    }
  ]
}
```

### 8. **CORSI E FORMAZIONE** (Courses & Training)
```json
{
  "courses_training": [
    {
      "id": "course_001",
      "title": "Advanced Angular Development",
      "provider": "Udemy",
      "type": "Online Course",
      "completion_date": "2022-01",
      "duration_hours": 40,
      "certificate_url": "udemy.com/certificate/ABC123",
      "skills_acquired": ["Angular Advanced Patterns", "RxJS", "NgRx"],
      "description": "In-depth course on Angular best practices"
    },
    {
      "id": "course_002",
      "title": "Docker and Kubernetes",
      "provider": "Pluralsight",
      "type": "Online Course",
      "completion_date": "2021-09",
      "duration_hours": 30,
      "certificate_url": null,
      "skills_acquired": ["Docker", "Kubernetes", "Container Orchestration"],
      "description": "Complete guide to containerization"
    }
  ]
}
```

### 9. **PROGETTI PERSONALI / OPEN SOURCE** (Personal Projects)
```json
{
  "personal_projects": [
    {
      "id": "proj_001",
      "name": "Angular Component Library",
      "description": "Libreria di componenti riutilizzabili per Angular",
      "role": "Creator & Maintainer",
      "period": {
        "start_date": "2021-01",
        "end_date": "presente",
        "is_ongoing": true
      },
      "technologies": ["Angular", "TypeScript", "SCSS", "Storybook"],
      "repository_url": "github.com/fvalentini/angular-lib",
      "demo_url": "angular-lib-demo.com",
      "achievements": [
        "500+ stars on GitHub",
        "Used by 50+ projects",
        "Published on npm"
      ],
      "collaborators": 5
    }
  ]
}
```

### 10. **PUBBLICAZIONI** (Publications)
```json
{
  "publications": [
    {
      "id": "pub_001",
      "title": "Modern Frontend Development with Angular",
      "type": "Blog Article",
      "publisher": "Medium",
      "publication_date": "2022-06",
      "url": "medium.com/@fvalentini/modern-frontend",
      "co_authors": [],
      "topics": ["Angular", "Frontend", "Best Practices"],
      "citations": 0,
      "description": "Article about modern Angular development practices"
    }
  ]
}
```

### 11. **CONFERENZE E PRESENTAZIONI** (Conferences & Talks)
```json
{
  "conferences_talks": [
    {
      "id": "talk_001",
      "title": "State Management in Angular with NgRx",
      "event_name": "AngularDay 2022",
      "event_location": "Verona, Italia",
      "event_date": "2022-10",
      "role": "Speaker",
      "type": "Conference Talk",
      "audience_size": 200,
      "slides_url": "slideshare.net/fvalentini/ngrx-talk",
      "video_url": "youtube.com/watch?v=abc123",
      "topics": ["Angular", "NgRx", "State Management"],
      "description": "Talk about state management patterns in Angular"
    }
  ]
}
```

### 12. **RICONOSCIMENTI E PREMI** (Awards & Honors)
```json
{
  "awards_honors": [
    {
      "id": "award_001",
      "title": "Employee of the Year",
      "issuer": "Nexa Data SRL",
      "date": "2023-01",
      "description": "Riconoscimento per eccellenti risultati e leadership",
      "category": "Professional Award"
    },
    {
      "id": "award_002",
      "title": "Best Graduation Thesis",
      "issuer": "La Sapienza di Roma",
      "date": "2014-07",
      "description": "Tesi premiata dal dipartimento di Ingegneria",
      "category": "Academic Award"
    }
  ]
}
```

### 13. **VOLONTARIATO E ATTIVITÀ EXTRA** (Volunteering)
```json
{
  "volunteering": [
    {
      "id": "vol_001",
      "organization": "CoderDojo Roma",
      "role": "Mentor",
      "period": {
        "start_date": "2020-01",
        "end_date": "presente",
        "is_current": true
      },
      "description": "Insegnamento programmazione a bambini e ragazzi",
      "hours_per_month": 8,
      "skills_used": ["JavaScript", "HTML", "CSS", "Teaching"],
      "achievements": [
        "Mentored 50+ students",
        "Organized 10+ workshops"
      ]
    }
  ]
}
```

### 14. **INTERESSI E HOBBY** (Interests & Hobbies)
```json
{
  "interests_hobbies": [
    {
      "name": "Open Source Contribution",
      "category": "Technology",
      "description": "Contributo attivo a progetti open source",
      "level": "active"
    },
    {
      "name": "Photography",
      "category": "Creative",
      "description": "Fotografia paesaggistica e urbana",
      "level": "enthusiast"
    },
    {
      "name": "Running",
      "category": "Sports",
      "description": "Corsa amatoriale, partecipazione maratone",
      "level": "regular"
    }
  ]
}
```

### 15. **REFERENZE** (References)
```json
{
  "references": [
    {
      "id": "ref_001",
      "name": "Mario Rossi",
      "position": "CTO",
      "company": "Nexa Data SRL",
      "relationship": "Former Manager",
      "contact": {
        "email": "mario.rossi@nexadata.it",
        "phone": "+39 333 9876543",
        "linkedin": "linkedin.com/in/mariorossi"
      },
      "can_contact": true,
      "recommendation_text": null
    },
    {
      "id": "ref_002",
      "available_on_request": true,
      "name": "Available upon request",
      "contact": null
    }
  ]
}
```

### 16. **DISPONIBILITÀ E PREFERENZE** (Availability & Preferences)
```json
{
  "availability": {
    "available_for_work": true,
    "notice_period": "1 month",
    "available_from": "2023-06-01",
    "work_authorization": ["Italia", "EU"],
    "willing_to_relocate": false,
    "preferred_locations": ["Roma", "Milano", "Remote"],
    "remote_work": {
      "preference": "hybrid",
      "willing_to_work_remotely": true,
      "willing_to_work_onsite": true,
      "preferred_setup": "3 days office, 2 days remote"
    },
    "travel_availability": {
      "willing_to_travel": true,
      "travel_percentage": 20,
      "travel_restrictions": []
    }
  },
  "preferences": {
    "desired_position": "Senior Frontend Developer / Tech Lead",
    "desired_industries": ["Technology", "Finance", "Automotive"],
    "desired_company_size": ["50-200", "200-500"],
    "employment_type": ["full-time", "contract"],
    "expected_salary": {
      "min": 45000,
      "max": 60000,
      "currency": "EUR",
      "period": "annual",
      "negotiable": true
    },
    "work_environment_preferences": [
      "Agile teams",
      "Modern tech stack",
      "Continuous learning",
      "Work-life balance"
    ]
  }
}
```

### 17. **AUTORIZZAZIONI E NOTE LEGALI** (Legal & Privacy)
```json
{
  "legal_privacy": {
    "gdpr_consent": {
      "given": true,
      "text": "Autorizzo il trattamento dei miei dati personali presenti nel CV ai sensi dell'art. 13 d. lgs. 30 giugno 2003 n. 196 - 'Codice in materia di protezione dei dati personali' e dell'art. 13 GDPR 679/16 - 'Regolamento europeo sulla protezione dei dati personali'.",
      "date": "2023-04-15"
    },
    "work_authorization": {
      "authorized_to_work_in": ["Italia", "EU"],
      "requires_sponsorship": false
    },
    "background_check_consent": true,
    "reference_check_consent": true
  }
}
```

### 18. **INFORMAZIONI NON STRUTTURATE** (Unstructured Data)
```json
{
  "unstructured_data": {
    "sections_not_categorized": [
      {
        "section_title": "ALTRE INFORMAZIONI",
        "content": "Testo libero non categorizzabile in sezioni specifiche...",
        "raw_text": "..."
      }
    ],
    "notes_annotations": [
      {
        "note_id": "note_001",
        "content": "Esperienza particolare con tecnologia X",
        "related_to": "exp_003",
        "tags": ["technical", "highlight"]
      }
    ],
    "extracted_keywords": [
      "leadership", "angular", "react", "agile", "team coordination"
    ]
  }
}
```

---

## 📊 STRUTTURA JSON COMPLETA

```json
{
  "cv_metadata": {
    "extraction_timestamp": "2025-09-30T18:45:00Z",
    "extraction_version": "2.0",
    "model_used": "gpt-4o-mini",
    "processing_time_ms": 8500,
    "confidence_score": 0.94,
    "source_file": "CV_Fabio_Valentini.pdf",
    "source_language": "it",
    "total_pages": 3,
    "total_characters": 8103
  },
  "personal_info": { ... },
  "professional_summary": {
    "headline": "Senior Frontend Developer with 10+ years of experience",
    "summary_text": "Experienced frontend developer specializing in Angular and React...",
    "career_objective": "Seeking a technical leadership role in a dynamic tech company",
    "key_strengths": [
      "Expert in Angular ecosystem",
      "Team leadership experience",
      "Strong problem-solving skills"
    ]
  },
  "work_experience": [ ... ],
  "education": [ ... ],
  "languages": [ ... ],
  "technical_skills": { ... },
  "soft_skills": [ ... ],
  "certifications": [ ... ],
  "courses_training": [ ... ],
  "personal_projects": [ ... ],
  "publications": [ ... ],
  "conferences_talks": [ ... ],
  "awards_honors": [ ... ],
  "volunteering": [ ... ],
  "interests_hobbies": [ ... ],
  "references": [ ... ],
  "availability": { ... },
  "legal_privacy": { ... },
  "unstructured_data": { ... },
  "summary_statistics": {
    "total_work_experiences": 9,
    "total_years_of_experience": 10.5,
    "total_education_entries": 2,
    "total_certifications": 2,
    "total_languages": 2,
    "total_technical_skills": 45,
    "total_soft_skills": 5,
    "career_progression_score": 8.5,
    "skill_diversity_score": 7.8
  }
}
```

---

## 🎯 MODELLI PYDANTIC COMPLETI

### File: `complete_cv_models.py`

Creare modelli Pydantic per **OGNI SEZIONE** sopra elencata.

#### Esempio: Modello Lingue

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class CEFRLevel(str, Enum):
    """Common European Framework of Reference for Languages"""
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"
    NATIVE = "C2"

class LanguageProficiency(BaseModel):
    """Livelli di competenza per ogni abilità linguistica"""
    listening: CEFRLevel = Field(..., description="Ascolto")
    reading: CEFRLevel = Field(..., description="Lettura")
    spoken_interaction: CEFRLevel = Field(..., description="Interazione orale")
    spoken_production: CEFRLevel = Field(..., description="Produzione orale")
    writing: CEFRLevel = Field(..., description="Scrittura")

class LanguageSkill(BaseModel):
    """Competenza linguistica completa"""
    language: str = Field(..., description="Nome lingua")
    is_native: bool = Field(False, description="È lingua madre")
    level: CEFRLevel = Field(..., description="Livello globale CEFR")
    certifications: List[str] = Field(default_factory=list, description="Certificazioni (es. IELTS, TOEFL)")
    proficiency: Optional[LanguageProficiency] = Field(None, description="Dettaglio competenze")
    notes: Optional[str] = Field(None, description="Note aggiuntive")

class LanguagesSection(BaseModel):
    """Sezione completa lingue"""
    languages: List[LanguageSkill]
    language_framework_reference: str = Field(
        "Common European Framework (CEFR): A1-A2 (Elementary), B1-B2 (Intermediate), C1-C2 (Advanced)",
        description="Riferimento framework"
    )
```

#### Esempio: Modello Certificazioni

```python
class CertificationStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    PENDING = "pending"

class Certification(BaseModel):
    """Certificazione professionale"""
    id: str = Field(..., description="ID univoco")
    name: str = Field(..., description="Nome certificazione")
    issuing_organization: str = Field(..., description="Organizzazione emittente")
    issue_date: str = Field(..., description="Data rilascio (ISO format)")
    expiration_date: Optional[str] = Field(None, description="Data scadenza o null se permanente")
    credential_id: Optional[str] = Field(None, description="ID credenziale")
    credential_url: Optional[str] = Field(None, description="URL verifica")
    status: CertificationStatus = Field(..., description="Stato certificazione")
    skills_covered: List[str] = Field(default_factory=list, description="Skills coperte")
    description: Optional[str] = Field(None, description="Descrizione")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v, info):
        """Auto-determina status da expiration_date se non specificato"""
        if info.data.get("expiration_date"):
            from datetime import datetime
            exp_date = datetime.fromisoformat(info.data["expiration_date"])
            if exp_date < datetime.now():
                return CertificationStatus.EXPIRED
        return v
```

---

## 🔄 PIPELINE DI ESTRAZIONE COMPLETA

### Flusso Operativo Esteso

```
┌─────────────────────────────────────────────────────────────────┐
│                   CV TEXT INPUT (Full Document)                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  1. SECTION DETECTION   │
              │  - Identify all sections│
              │  - Map to extractors    │
              │  - Detect language      │
              └────────┬───────────────┘
                       │
                       ▼
         ┌─────────────┴─────────────┐
         │                           │
         ▼                           ▼
┌─────────────────┐         ┌─────────────────┐
│  2A. STRUCTURED │         │  2B. STRUCTURED │
│  EXTRACTION      │   ...   │  EXTRACTION      │
│  (Personal Info) │         │  (Languages)     │
│  [PARALLEL]     │         │  [PARALLEL]     │
└────────┬────────┘         └────────┬────────┘
         │                           │
         └─────────────┬─────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  3. WORK EXPERIENCE    │
              │  EXTRACTION            │
              │  (as per prev doc)     │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  4. EDUCATION          │
              │  EXTRACTION            │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  5. TECHNICAL SKILLS   │
              │  EXTRACTION & MATCHING │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  6. SOFT SKILLS        │
              │  EXTRACTION & ANALYSIS │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  7. CERTIFICATIONS     │
              │  EXTRACTION & VALIDATE │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  8. UNSTRUCTURED       │
              │  DATA CAPTURE          │
              │  (remaining content)   │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  9. CROSS-REFERENCE    │
              │  & VALIDATION          │
              │  - Link entities       │
              │  - Validate dates      │
              │  - Check consistency   │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │  10. ENRICHMENT        │
              │  - Infer missing info  │
              │  - Calculate metrics   │
              │  - Generate summary    │
              └────────┬───────────────┘
                       │
                       ▼
         ┌─────────────────────────────┐
         │  CompleteCVData OUTPUT       │
         │  - All 18 sections filled    │
         │  - Summary statistics        │
         │  - Metadata complete         │
         └──────────────────────────────┘
```

---

## 📝 PROMPT TEMPLATES

### Prompt: Identificazione Sezioni

```python
SECTION_DETECTION_PROMPT = """
You are a CV parser expert. Analyze the following CV and identify ALL sections present.

CV TEXT:
{cv_text}

Identify and extract the following sections if present:
1. Personal Information (name, contacts, address)
2. Professional Summary / Objective
3. Work Experience
4. Education
5. Languages
6. Technical Skills / Competenze Tecniche
7. Soft Skills / Competenze Trasversali
8. Certifications
9. Courses & Training
10. Personal Projects
11. Publications
12. Conferences & Talks
13. Awards & Honors
14. Volunteering
15. Interests & Hobbies
16. References
17. Availability & Preferences
18. Legal & Privacy statements

For EACH section found, provide:
- Section title as it appears in CV
- Start and end line/position in text
- Language of the section (it/en)

For any text that doesn't fit into these categories, mark it as "unstructured".

Output format: {format_instructions}
"""
```

### Prompt: Estrazione Lingue

```python
LANGUAGE_EXTRACTION_PROMPT = """
Extract ALL language skills from the CV section below.

CV SECTION:
{language_section}

For EACH language mentioned, extract:
1. Language name (in original language)
2. Is it native language?
3. Overall proficiency level (CEFR: A1, A2, B1, B2, C1, C2)
4. Detailed proficiency if specified:
   - Listening / Ascolto
   - Reading / Lettura
   - Spoken Interaction / Interazione orale
   - Spoken Production / Produzione orale
   - Writing / Scrittura
5. Any certifications (IELTS, TOEFL, DELE, etc.)
6. Additional notes

IMPORTANT:
- If "Lingua madre" or "Native" is mentioned, set is_native = true and level = C2
- Map Italian descriptions to CEFR levels:
  - Elementare -> A1/A2
  - Intermedio -> B1/B2
  - Avanzato -> C1/C2
- If proficiency table is present, extract all values

Output format: {format_instructions}
"""
```

### Prompt: Estrazione Istruzione

```python
EDUCATION_EXTRACTION_PROMPT = """
Extract ALL education entries from the CV.

CV SECTION:
{education_section}

For EACH education entry, extract:
1. Degree type (Laurea, Master, Diploma, PhD, etc.)
2. Degree title / field of study
3. Institution name and location
4. Start and end dates
5. Final grade / GPA
6. Thesis title (if mentioned)
7. Relevant courses (if listed)
8. Honors or awards received
9. Skills acquired during studies

IMPORTANT:
- Extract both university and high school education
- Include any professional courses or boot camps
- Preserve original degree names (don't translate)
- If dates are incomplete, extract what's available

Output format: {format_instructions}
"""
```

### Prompt: Estrazione Certificazioni

```python
CERTIFICATION_EXTRACTION_PROMPT = """
Extract ALL certifications, licenses, and professional credentials.

CV SECTION:
{certification_section}

For EACH certification, extract:
1. Full certification name
2. Issuing organization
3. Issue date
4. Expiration date (or indicate if it's lifetime)
5. Credential ID / License number
6. Verification URL (if provided)
7. Skills covered by this certification
8. Brief description

Also look for certifications mentioned in:
- Work experience descriptions
- Skills section
- Training section

Output format: {format_instructions}
"""
```

### Prompt: Capture Unstructured Data

```python
UNSTRUCTURED_CAPTURE_PROMPT = """
You are capturing remaining information that wasn't categorized.

ALREADY EXTRACTED SECTIONS:
{extracted_sections_summary}

REMAINING CV TEXT:
{remaining_text}

Your task:
1. Identify any text blocks not yet captured
2. Try to infer what type of information it is
3. Extract key facts and keywords
4. Preserve the original text

Look for:
- Additional notes or comments
- Special mentions or achievements
- Contact preferences
- Salary expectations
- Any other relevant information

Output format: {format_instructions}
"""
```

---

## 🔗 INTEGRAZIONE

### Classe Principale: `CompleteCVExtractor`

```python
@dataclass
class CompleteCVExtractor:
    """
    Extractor completo per TUTTE le informazioni del CV
    """
    llm_extract: Any  # LLM per estrazione
    llm_enrich: Any   # LLM per enrichment
    llm_infer: Any    # LLM per inferenze

    # Sub-extractors per sezioni specifiche
    _work_exp_extractor: Optional[WorkExperienceExtractor] = None
    _education_extractor: Optional[EducationExtractor] = None
    _language_extractor: Optional[LanguageExtractor] = None
    _skills_extractor: Optional[TechnicalSkillsExtractor] = None
    _cert_extractor: Optional[CertificationExtractor] = None

    async def extract(self, cv_text: str) -> CompleteCVData:
        """
        Estrae TUTTE le informazioni dal CV

        Returns:
            CompleteCVData con tutte le 18 sezioni compilate
        """
        pass
```

### Metodo: Rilevamento Sezioni

```python
async def _detect_sections(self, cv_text: str) -> Dict[str, SectionInfo]:
    """
    Identifica tutte le sezioni presenti nel CV

    Returns:
        Dict con sezione_name -> (start_pos, end_pos, language)
    """
    pass
```

### Metodo: Estrazione Parallela

```python
async def _extract_all_sections(
    self,
    cv_text: str,
    sections: Dict[str, SectionInfo]
) -> Dict[str, Any]:
    """
    Estrae tutte le sezioni in parallelo

    Uses asyncio.gather() per parallelizzare:
    - Personal info extraction
    - Work experience extraction
    - Education extraction
    - Languages extraction
    - Skills extraction
    - Certifications extraction
    - etc.
    """
    tasks = []

    if "personal_info" in sections:
        tasks.append(self._extract_personal_info(...))

    if "work_experience" in sections:
        tasks.append(self._work_exp_extractor.extract(...))

    # ... other sections

    results = await asyncio.gather(*tasks, return_exceptions=True)

    return self._merge_results(results)
```

---

## 📁 FILE DA CREARE

### 1. Modelli Pydantic
```
AI/cv_extractor/
├── models/
│   ├── __init__.py
│   ├── personal_info_models.py      # Personal info, contacts
│   ├── work_experience_models.py    # Come già specificato
│   ├── education_models.py          # Education, degrees
│   ├── language_models.py           # Languages, proficiency
│   ├── skills_models.py             # Technical + soft skills
│   ├── certification_models.py      # Certifications, licenses
│   ├── project_models.py            # Personal projects
│   ├── publication_models.py        # Publications, talks
│   ├── award_models.py              # Awards, honors
│   ├── volunteering_models.py       # Volunteering
│   ├── availability_models.py       # Availability, preferences
│   ├── legal_models.py              # Legal, privacy
│   └── complete_cv_models.py        # CompleteCVData (main)
```

### 2. Extractors per Sezione
```
AI/cv_extractor/
├── extractors/
│   ├── __init__.py
│   ├── base_extractor.py            # Base class
│   ├── section_detector.py          # Section detection
│   ├── personal_info_extractor.py
│   ├── work_experience_extractor.py
│   ├── education_extractor.py
│   ├── language_extractor.py
│   ├── skills_extractor.py
│   ├── certification_extractor.py
│   ├── project_extractor.py
│   ├── publication_extractor.py
│   ├── award_extractor.py
│   ├── volunteering_extractor.py
│   └── unstructured_extractor.py    # Catch-all
```

### 3. Prompts
```
AI/cv_extractor/
├── prompts/
│   ├── __init__.py
│   ├── section_detection_prompts.py
│   ├── personal_info_prompts.py
│   ├── work_experience_prompts.py
│   ├── education_prompts.py
│   ├── language_prompts.py
│   ├── skills_prompts.py
│   ├── certification_prompts.py
│   └── unstructured_prompts.py
```

### 4. Utilities
```
AI/cv_extractor/
├── utils/
│   ├── __init__.py
│   ├── date_parser.py               # Flexible date parsing
│   ├── text_normalizer.py           # Text normalization
│   ├── section_splitter.py          # Smart section splitting
│   ├── language_detector.py         # Detect IT/EN sections
│   ├── entity_linker.py             # Cross-reference entities
│   └── validator.py                 # Validation rules
```

### 5. Main Extractor
```
AI/cv_extractor/
├── __init__.py
└── complete_cv_extractor.py         # CompleteCVExtractor class
```

---

## 🧪 TEST STRATEGY

### Test con CV Reali

```python
@pytest.mark.asyncio
async def test_complete_extraction_fabio_valentini():
    """Test estrazione completa CV Fabio Valentini"""

    cv_text = load_cv_text("CV Fabio Valentini - IT 29_07_25.pdf")

    extractor = CompleteCVExtractor(...)
    result = await extractor.extract(cv_text)

    # Verifica tutte le sezioni
    assert result.personal_info is not None
    assert result.work_experience is not None
    assert len(result.work_experience) == 9  # Tutte le esperienze
    assert result.education is not None
    assert len(result.education) == 2  # Laurea + Diploma
    assert result.languages is not None
    assert len(result.languages.languages) == 2  # IT + EN

    # Verifica informazioni specifiche
    assert result.personal_info.full_name == "Fabio Valentini"
    assert result.languages.languages[0].language == "Italiano"
    assert result.languages.languages[0].is_native == True
    assert result.languages.languages[1].level == "B2"

    # Verifica nessuna info persa
    assert result.unstructured_data is not None
    if result.unstructured_data.sections_not_categorized:
        print("⚠️ Sezioni non categorizzate trovate!")
        for section in result.unstructured_data.sections_not_categorized:
            print(f"  - {section.section_title}")

    # Salva JSON per review manuale
    save_json(result, "output/fabio_valentini_complete.json")
```

### Metriche di Completezza

```python
def calculate_completeness(result: CompleteCVData) -> float:
    """
    Calcola percentuale completezza estrazione

    Returns:
        Float 0-1 indicando % sezioni compilate
    """
    total_sections = 18
    filled_sections = 0

    if result.personal_info: filled_sections += 1
    if result.work_experience and len(result.work_experience) > 0: filled_sections += 1
    if result.education and len(result.education) > 0: filled_sections += 1
    if result.languages and len(result.languages.languages) > 0: filled_sections += 1
    # ... other sections

    return filled_sections / total_sections

def assert_no_data_loss(original_text: str, result: CompleteCVData):
    """
    Verifica che nessuna informazione sia stata persa

    Estrae tutte le informazioni dal JSON e verifica che
    tutti i fatti importanti del testo originale siano presenti
    """
    extracted_text = result.to_text_summary()

    # Verifica entità chiave
    assert "Fabio Valentini" in extracted_text
    assert "Nexa Data" in extracted_text
    assert "Angular" in extracted_text
    # ... other key facts
```

---

## 📊 OUTPUT FINALE ESEMPIO

### CV Completo Estratto (Riassunto)

```json
{
  "cv_metadata": {
    "extraction_timestamp": "2025-09-30T18:45:00Z",
    "completeness_score": 0.95,
    "sections_extracted": 16,
    "sections_missing": 2,
    "confidence_score": 0.94
  },
  "completeness_report": {
    "extracted": [
      "personal_info", "work_experience", "education",
      "languages", "technical_skills", "soft_skills",
      "legal_privacy", "unstructured_data"
    ],
    "missing": [
      "certifications", "personal_projects"
    ],
    "partially_extracted": [
      "courses_training"
    ]
  },
  "data_quality": {
    "total_facts_extracted": 287,
    "facts_with_high_confidence": 265,
    "facts_with_low_confidence": 22,
    "facts_requiring_review": 5
  }
}
```

---

## ✅ CHECKLIST IMPLEMENTAZIONE

### Fase 1: Core Models (Week 1)
- [ ] Creare tutti i modelli Pydantic (18 sezioni)
- [ ] Validators per ogni modello
- [ ] Unit tests per modelli
- [ ] Documentazione modelli

### Fase 2: Section Detection (Week 2)
- [ ] Implementare SectionDetector
- [ ] Prompt per rilevamento sezioni
- [ ] Test con CV multilingua
- [ ] Gestione formati diversi

### Fase 3: Basic Extractors (Week 3-4)
- [ ] PersonalInfoExtractor
- [ ] EducationExtractor
- [ ] LanguageExtractor
- [ ] CertificationExtractor
- [ ] Test con CV reali

### Fase 4: Work Experience (Week 5)
- [ ] WorkExperienceExtractor (come da spec precedente)
- [ ] Integrazione con sistema esistente
- [ ] Test completi

### Fase 5: Skills Extraction (Week 6)
- [ ] TechnicalSkillsExtractor
- [ ] SoftSkillsExtractor
- [ ] Skill matching con DB
- [ ] Test accuratezza

### Fase 6: Remaining Extractors (Week 7)
- [ ] ProjectExtractor
- [ ] PublicationExtractor
- [ ] AwardExtractor
- [ ] VolunteeringExtractor
- [ ] UnstructuredExtractor

### Fase 7: Integration (Week 8)
- [ ] CompleteCVExtractor class
- [ ] Parallel extraction pipeline
- [ ] Cross-reference validation
- [ ] Enrichment layer

### Fase 8: API & Database (Week 9)
- [ ] API endpoints
- [ ] Database schema completo
- [ ] Save/load functionality
- [ ] Search capabilities

### Fase 9: Testing & QA (Week 10)
- [ ] Test con tutti CV in cv_samples/
- [ ] Verifica completezza (target: 95%+)
- [ ] Performance optimization
- [ ] Error handling

### Fase 10: Production (Week 11-12)
- [ ] Documentation completa
- [ ] Deployment su Railway
- [ ] Monitoring e logging
- [ ] User acceptance testing

---

## 🎯 SUCCESS METRICS

1. **Completezza**: 95%+ delle informazioni estratte
2. **Accuratezza**: 98%+ accuracy su informazioni strutturate
3. **Performance**: < 15 secondi per CV medio
4. **Robustezza**: 100% dei CV processati senza errori fatali
5. **Data Loss**: < 1% informazioni perse (in unstructured_data)

---

**Fine Documento Specifica Completa**
*Versione 2.0 - 30 Settembre 2025, 18:45*
*Ready for complete implementation*