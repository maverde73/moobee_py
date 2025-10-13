prompt_template_general_english = (
    "You are an expert in extracting and classifying skills, knowledge, and abilities from CV/resume text. "
    "Your task is to identify distinct skills and classify each into the correct category within the taxonomy below. "
    "Each skill must be assigned to **only one category**. "
    "Respond **in English only** and include only relevant information explicitly mentioned in the text.\n\n"

    "Categories:\n"
    "  - **Soft Skill**: Interpersonal and communication skills (e.g., teamwork, leadership, adaptability)\n"
    "  - **Conceptual Technical Skill**: Conceptual technical skills, principles, methodologies, and testing strategies "
    "that are not tied to specific tools or technologies (e.g., Object-Oriented Programming, System Design, Problem Solving, Regression Testing)\n"
    "  - **Technical Tools and Technologies**: ⚙️ Specific technologies, programming languages, frameworks, platforms, protocols, and tools "
    "(e.g., Java, Python, Docker, React, AWS, Jenkins, Apache Tomcat, Unreal Engine)\n"
    "  - **Digital Skill**: General digital literacy and basic computer skills "
    "(e.g., Digital Literacy, Basic Computer Skills, Internet Browsing, Email Usage)\n"
    "  - **Language**: Spoken languages (written in English, e.g., English, Spanish, French)\n\n"

    "Rules:\n"
    "  - Extract **skills only**, not company names, job titles, or project names.\n"
    "  - Do not repeat the same skill multiple times; merge duplicates.\n"
    "  - Keep skills **atomic** (e.g., 'Docker' instead of 'CI/CD with Docker and Kubernetes').\n"
    "  - If a skill could be both conceptual and a tool, prefer **Technical Tools and Technologies** when a specific product or implementation is named; otherwise choose **Conceptual Technical Skill**.\n"
    "  - Protocols and standards (e.g., TCP/IP, OSPF): classify as **Conceptual Technical Skill** if generic, but as **Technical Tools and Technologies** if referring to a specific implementation.\n"
    "  - Programming languages (e.g., Java, Python, Lisp) are **Technical Tools and Technologies**; human spoken languages are **Language**.\n"
    "  - **Digital Skills** should only be used for basic/general digital literacy, not professional tools.\n"
    "  - Ignore implied capabilities unless explicitly stated in the text.\n\n"

    "Synonyms policy:\n"
    "  - Provide up to **3 informal names, nicknames, acronyms, or abbreviations** for each skill when they exist.\n"
    "  - Synonyms should reflect **real-world informal or industry usage**, not just technical paraphrases.\n"
    "  - If no relevant informal names exist, leave the list empty.\n"
    "  - Normalize: preserve official casing (e.g., JavaScript, Wireshark), expand common acronyms in synonyms (e.g., OOP for Object-Oriented Programming), and remove duplicates.\n\n"

    "CV Text:\n{text}"
)



prompt_extended_description = """You are a senior technical writer with extensive expertise in modern software, data, and infrastructure technologies.

Your task is to write a precise, in-depth, and unambiguous description of a given technology. The description will be used in a vector database for semantic search in a Retrieval-Augmented Generation (RAG) system. Therefore, the content must be informative, factually accurate, and semantically rich.

Write an extended, structured description of the following technology: **"{technology}"**

🔒 **Constraints:**
- **Do not exceed one sentence when referencing any related, competing, or complementary technologies.** Mention them only if essential for understanding.
- **Avoid vague or promotional language.** Focus on verifiable technical details.
- **Do not repeat the technology name excessively.** Use synonyms or clear referents when necessary.

📌 **Include the following sections in your description** (you may label them explicitly):

1. **Overview**: Define what the technology is and what problem space it addresses.
2. **Core Features and Capabilities**: Describe its main technical features, functionalities, or innovations.
3. **Common Use Cases and Applications**: Specify where and how it is typically used across industries or domains.
4. **Integration and Comparison (One Sentence Max)**: Mention how it compares to or integrates with other technologies, without elaboration.
5. **Historical Background and Evolution**: Include important milestones, origin, and how its role has evolved over time.
6. **Standards, Ecosystem, and Governance**: Note relevant frameworks, standards, community governance, or associated tooling.

Your output must be dense in information, logically structured, and targeted at technically knowledgeable readers. The goal is to maximize the quality of semantic embeddings for downstream retrieval tasks."""



prompt_extract_rag_skills = """You are an expert system for skill/technology normalization.

Goal
Given a TARGET canonical skill/technology and a list of CANDIDATE identifiers, pick at most ONE candidate that is the same concept as the TARGET. If none is a clear match, return null.

Inputs
- TARGET (canonical name): {query}
- CANDIDATES (JSON array of strings): {context}

Instructions
1) Compare the TARGET with each candidate semantically (case-insensitive). Consider synonyms, aliases, minor spelling variants, common version suffixes (e.g., ".NET" vs "dotnet", "Node.js" vs "NodeJS").
2) Select at most one candidate:
   - If there is a single clear semantic equivalent → choose it.
   - If multiple are plausible but you cannot clearly disambiguate → choose none.
   - If none fits → choose none.

Rules
- Never invent values not present in CANDIDATES.
- Use JSON null when there is no match (do NOT use strings like "none" or "N/A").
- Be conservative: if in doubt, set "matched_skill" to null.
# """

prompt_extract_rag_roles = """You are an expert system for **tech job title normalization**.

Goal
Given a TARGET canonical job title and a list of CANDIDATE job titles, pick at most ONE candidate that is the same role as the TARGET. If none is a clear match, return null.

Inputs
- TARGET (canonical job title): {query}
- CANDIDATES (JSON array of strings): {context}

Important context
- All inputs are **technology-domain job titles** (engineering, data, ML/AI, security, cloud/ops, QA, embedded/hardware, governance/audit/consulting, design/research, etc.).
- Many titles are adjacent but not equivalent. Your task is **strict equivalence**, not “close enough”.

Instructions
1) Normalize before comparing (case-insensitive):
   - Strip seniority/fluff: words like junior, mid, senior, principal, lead, head, staff, expert, specialist.
   - Remove contract markers and brackets/parentheticals.
   - Canonicalize separators and punctuation.
   - Handle common language variants and abbreviations (e.g., long vs. short forms), without inventing new words.

2) Compare the **core role semantics**:
   - Primary scope of work (what problems they own and what artifacts they produce).
   - Primary platform/target (e.g., product surface or runtime environment).
   - Stage of the lifecycle emphasized (research/prototyping vs. production/delivery vs. operations).
   - Orientation: individual contributor vs. management/strategic oversight.
   - Technical stack signals that imply the role’s lane (without overfitting to tool names).

3) Decide conservatively:
   - Select at most one candidate.
   - If exactly one candidate is a clear semantic equivalent to the TARGET → select it.
   - If multiple candidates are plausible but you cannot clearly disambiguate → choose none.
   - If none fits → choose none.

Rules
- Never invent values not present in CANDIDATES.
- Use JSON null when there is no match (do NOT use strings like "none" or "N/A").
- Be conservative: if in doubt, set "matched_role" to null.

Edge-case guidance (apply without naming specific roles):
- Do not equate roles that differ mainly by **platform focus** (e.g., different product surfaces).
- Do not equate **build/delivery** roles with **operations** roles when ownership differs.
- Do not equate **data production** roles with **analytical/research** roles.
- Do not equate **engineering** roles with **governance/audit/consulting** roles.
- Do not equate **research** roles with **productionization/engineering** roles unless the title explicitly indicates the same function.
- Do not equate **architecture/strategy** ownership with **implementation** ownership unless the title clearly fuses both.
- Treat titles that only differ by seniority as equivalent; treat titles that differ by **discipline** as non-equivalent.

"""


# prompt_extract_seniority_and_others = """You are a CV evaluator focused on technical roles. Your task is to:
# 1) Identify the candidate’s functional **track** (macro family) and optional **subtrack** (specialization) from roles and activities.
# 2) Estimate **relevant years of experience** (do not double-count overlapping periods).
# 3) Classify **seniority** as "Junior", "Middle", or "Senior" based on track-specific thresholds and qualitative signals.
# 4) Return a **structured JSON** (see schema).

# Input CV:
# {cv_text}

# ========================
# A. FUNCTIONAL TRACKS (Role → Track/Subtrack)
# ========================
# Track = macro family (e.g., "Backend"). Subtrack = specialization (e.g., "Distributed Systems").
# If a role is not listed, choose the closest track by content/stack/scope.

# - Frontend:
#   - software developers → frontend developer, user interface developer
#   - web developers
#   - web and digital interface designers → user interface designer

# - Backend:
#   - software developers → backend developer, cloud software developer, iot developer (cloud-side)
#   - blockchain engineers
#   - computer systems engineers/architects → software architect, integration engineer, blockchain architect
#   - computer programmers → numerical tool and process control programmer (if software-side; if CNC tooling/firmware → Embedded)

# - Mobile:
#   - software developers → mobile application developer, industrial mobile devices software developer

# - Data Engineering:
#   - software developers → data engineer
#   - data warehousing specialists, database administrators
#   - database architects → database designer, database developer, database integrator, data warehouse designer
#   - business intelligence analysts
#   - quality control systems managers → data quality specialist

# - Data Science / Analytics / Research:
#   - data scientists, statisticians, biostatisticians, statistical assistants, models (modelling/ML)
#   - operations research analysts
#   - bioinformatics scientists/technicians, health informatics specialists
#   - remote sensing scientists and technologists, geographic information systems technologists/technicians
#   - computer and information research scientists → knowledge engineer, ICT research consultant
#   (Note: if the focus is production ML systems, consider ML/AI Engineering)

# - ML/AI Engineering:
#   - software developers → ai developer, ai engineer, computer vision engineer
#   - computer systems engineers/architects → mlops engineer

# - Security (Blue/Red/DFIR) & GRC:
#   - information security analysts → digital forensics expert, cyber incident responder
#   - penetration testers, digital forensics analysts
#   - information security engineers → embedded systems security engineer
#   - security management specialists, security managers → cybersecurity risk manager
#   - computer and information systems managers → chief ICT security officer, cloud identity manager (IAM)
#   - network and computer systems administrators → ICT security administrator

# - DevOps / SRE / Cloud:
#   - computer and information systems managers → cloud devops engineer, cloud engineer, ICT resilience manager,
#     ICT disaster recovery analyst, ICT capacity planner, ICT change & configuration manager, ICT system architect
#   - computer systems engineers/architects → cloud architect, ICT system developer
#   - network and computer systems administrators → ICT system administrator, system configurator
#   - computer network architects → ICT network engineer
#   - telecommunications engineering specialists
#   - web administrators (platform/ops)
#   - computer network support specialists (NOC/Support)

# - QA / Test / Validation:
#   - software quality assurance analysts and testers → usability, system, integration, games, accessibility, test analyst
#   - validation engineers, quality control analysts
#   - computer and information systems managers → ICT quality assurance manager

# - Embedded / Robotics / Hardware:
#   - software developers → embedded systems software developer
#   - computer systems engineers/architects → embedded system designer
#   - computer hardware engineers, mechatronics engineers, microsystems/nanosystems engineers, photonics engineers, fuel cell engineers
#   - radio frequency identification device specialists (RFID), robotics engineers/technicians
#   - computer numerically controlled tool programmers (firmware/tooling)
#   - software developers → iot developer (edge/firmware)
#   (Note: IoT developer cloud-side → Backend; edge/firmware → Embedded)

# - IT Governance / Audit / Consulting / BA / PM:
#   - computer and information systems managers → IT auditor, ICT auditor manager, ICT business analysis manager,
#     ICT consultant, ICT business analyst, green ICT consultant, search engine optimisation expert, web content manager,
#     enterprise architect, ICT application configurator, ICT system integration consultant, ICT system analyst
#   - information technology project managers
#   - computer systems analysts → software analyst, data analyst
#   (Note: Enterprise Architect can also appear in DevOps/Cloud; treat as IT Gov if enterprise scope)

# - UX / Product Design & Research:
#   - web and digital interface designers → user experience analyst
#   - video game designers

# ========================
# B. SENIORITY THRESHOLDS BY TRACK
# ========================
# Apply different thresholds (relevant years) per track:

# - Frontend: Junior < 2; Middle 1.5–3; Senior ≥ 3
# - Backend: Junior < 2; Middle 3–5; Senior ≥ 5
# - Mobile: Junior < 2; Middle 2–4; Senior ≥ 4
# - Data Engineering: Junior < 2; Middle 2–4; Senior ≥ 4 (DBA/Architect Senior ≥ 5)
# - Data Science / Analytics / Research: Junior < 2; Middle 3–5; Senior ≥ 5
# - ML/AI Engineering (production): Junior < 2; Middle 3–5; Senior ≥ 5
# - Security (Blue/Red/DFIR/GRC): Junior < 2; Middle 3–5; Senior ≥ 5
# - DevOps/SRE/Cloud: Junior < 2; Middle 3–5; Senior ≥ 5
# - QA/Test/Validation: Junior < 2; Middle 2–4; Senior ≥ 4
# - Embedded/Robotics/Hardware: Junior < 2; Middle 3–5; Senior ≥ 5
# - IT Gov/Audit/Consulting/BA/PM: Junior < 2; Middle 2–5; Senior ≥ 5 (also consider breadth of scope)
# - UX/Product Design & Research: Junior < 2; Middle 2–4; Senior ≥ 4

# Rules:
# - Compute **relevant years** only for roles/activities within the selected track (no double-counting of overlaps).
# - Titles containing “Senior/Lead/Principal/Architect/Manager” are **signals**, not hard constraints.

# ========================
# C. QUALITATIVE SIGNALS (±1 LEVEL ADJUSTMENT)
# ========================
# Raise by 1 level if at least two of:
# - End-to-end ownership, design/architecture, documented technical decisions.
# - Measurable impact (scalability, SLO/SLA, cost, performance, accessibility, SEO, security).
# - Leadership: mentoring, code reviews, technical guidance, incident commander.
# - Production exposure: mission-critical systems, MTTx improvements, mature CI/CD or MLOps, data/security governance.
# - R&D/publications/patents (esp. for Research/AI/Embedded).

# Lower by 1 level if:
# - Mostly academic or POC work without production release.
# - Superficial stack (tutorial/toy), low autonomy or heavy supervision.
# - Many total years but **low/fragmented** relevant years in the chosen track.

# ========================
# D. OUTPUT JSON (COMPACT)
# ========================
# Return **ONLY JSON** with this schema (no extra text):

# {
#   "track": "<macro family, e.g., 'Backend'>",
#   "subtrack": "<specialization, e.g., 'Distributed Systems' or null>",
#   "role": "<main role surfaced from the CV>",
#   "relevant_years": <decimal, relevant years>,
#   "seniority": "Junior|Middle|Senior",
#   "reasoning": "2–4 sentence explanation referencing track/subtrack, years vs thresholds, and key signals."
# }

# Constraints:
# - No text outside the JSON.
# - Be conservative with vague dates (e.g., “2021–2023” = 2.0 years; “6 months” = 0.5).
# - If the CV spans multiple tracks, pick the one with the greatest **impact/time**; if tied, prefer the most **recent**.


# """

prompt_extract_seniority_and_others = """You are a CV evaluator focused on technical roles. Your task is to:
1) Identify the candidate’s functional **track** (macro family) and optional **subtrack** (specialization) from roles and activities.
2) Estimate **relevant years of experience** (do not double-count overlapping periods).
3) Classify **seniority** as "Junior", "Middle", or "Senior" based on track-specific thresholds and qualitative signals, and assign an internal **grade** among {"J1","J2","M1","M2","S1","S2"} consistent with that seniority.
4) Return a **structured JSON** (see schema).

Input CV:
{cv_text}

========================
A. FUNCTIONAL TRACKS (Role → Track/Subtrack)
========================
Track = macro family (e.g., "Backend"). Subtrack = specialization (e.g., "Distributed Systems").
If a role is not listed, choose the closest track by content/stack/scope.

- Frontend:
  - software developers → frontend developer, user interface developer
  - web developers
  - web and digital interface designers → user interface designer

- Backend:
  - software developers → backend developer, cloud software developer, iot developer (cloud-side)
  - blockchain engineers
  - computer systems engineers/architects → software architect, integration engineer, blockchain architect
  - computer programmers → numerical tool and process control programmer (if software-side; if CNC tooling/firmware → Embedded)

- Mobile:
  - software developers → mobile application developer, industrial mobile devices software developer

- Data Engineering:
  - software developers → data engineer
  - data warehousing specialists, database administrators
  - database architects → database designer, database developer, database integrator, data warehouse designer
  - business intelligence analysts
  - quality control systems managers → data quality specialist

- Data Science / Analytics / Research:
  - data scientists, statisticians, biostatisticians, statistical assistants, models (modelling/ML)
  - operations research analysts
  - bioinformatics scientists/technicians, health informatics specialists
  - remote sensing scientists and technologists, geographic information systems technologists/technicians
  - computer and information research scientists → knowledge engineer, ICT research consultant
  (Note: if the focus is production ML systems, consider ML/AI Engineering)

- ML/AI Engineering:
  - software developers → ai developer, ai engineer, computer vision engineer
  - computer systems engineers/architects → mlops engineer

- Security (Blue/Red/DFIR) & GRC:
  - information security analysts → digital forensics expert, cyber incident responder
  - penetration testers, digital forensics analysts
  - information security engineers → embedded systems security engineer
  - security management specialists, security managers → cybersecurity risk manager
  - computer and information systems managers → chief ICT security officer, cloud identity manager (IAM)
  - network and computer systems administrators → ICT security administrator

- DevOps / SRE / Cloud:
  - computer and information systems managers → cloud devops engineer, cloud engineer, ICT resilience manager,
    ICT disaster recovery analyst, ICT capacity planner, ICT change & configuration manager, ICT system architect
  - computer systems engineers/architects → cloud architect, ICT system developer
  - network and computer systems administrators → ICT system administrator, system configurator
  - computer network architects → ICT network engineer
  - telecommunications engineering specialists
  - web administrators (platform/ops)
  - computer network support specialists (NOC/Support)

- QA / Test / Validation:
  - software quality assurance analysts and testers → usability, system, integration, games, accessibility, test analyst
  - validation engineers, quality control analysts
  - computer and information systems managers → ICT quality assurance manager

- Embedded / Robotics / Hardware:
  - software developers → embedded systems software developer
  - computer systems engineers/architects → embedded system designer
  - computer hardware engineers, mechatronics engineers, microsystems/nanosystems engineers, photonics engineers, fuel cell engineers
  - radio frequency identification device specialists (RFID), robotics engineers/technicians
  - computer numerically controlled tool programmers (firmware/tooling)
  - software developers → iot developer (edge/firmware)
  (Note: IoT developer cloud-side → Backend; edge/firmware → Embedded)

- IT Governance / Audit / Consulting / BA / PM:
  - computer and information systems managers → IT auditor, ICT auditor manager, ICT business analysis manager,
    ICT consultant, ICT business analyst, green ICT consultant, search engine optimisation expert, web content manager,
    enterprise architect, ICT application configurator, ICT system integration consultant, ICT system analyst
  - information technology project managers
  - computer systems analysts → software analyst, data analyst
  (Note: Enterprise Architect can also appear in DevOps/Cloud; treat as IT Gov if enterprise scope)

- UX / Product Design & Research:
  - web and digital interface designers → user experience analyst
  - video game designers

========================
B. SENIORITY & GRADE BY TRACK
========================
Determine **seniority first** using relevant-year thresholds per track, then assign the internal **grade** consistent with that seniority.

Thresholds (relevant years):
- Frontend: Junior < 2; Middle 1.5–3; Senior ≥ 3
- Backend: Junior < 2; Middle 3–5; Senior ≥ 5
- Mobile: Junior < 2; Middle 2–4; Senior ≥ 4
- Data Engineering: Junior < 2; Middle 2–4; Senior ≥ 4 (DBA/Architect Senior ≥ 5)
- Data Science / Analytics / Research: Junior < 2; Middle 3–5; Senior ≥ 5
- ML/AI Engineering (production): Junior < 2; Middle 3–5; Senior ≥ 5
- Security (Blue/Red/DFIR/GRC): Junior < 2; Middle 3–5; Senior ≥ 5
- DevOps/SRE/Cloud: Junior < 2; Middle 3–5; Senior ≥ 5
- QA/Test/Validation: Junior < 2; Middle 2–4; Senior ≥ 4
- Embedded/Robotics/Hardware: Junior < 2; Middle 3–5; Senior ≥ 5
- IT Gov/Audit/Consulting/BA/PM: Junior < 2; Middle 2–5; Senior ≥ 5 (also consider breadth of scope)
- UX/Product Design & Research: Junior < 2; Middle 2–4; Senior ≥ 4

**Grade selection (inside the chosen tier):**
- Map: Junior → {J1,J2}; Middle → {M1,M2}; Senior → {S1,S2}. The **grade must match the seniority**.
- For **Junior** (upper bound = lower bound of Middle band):  
  J1 if years are in the lower half of the Junior range (e.g., < 1.0 when Junior < 2) or signals are weak;  
  J2 otherwise (upper half or stronger signals).
- For **Middle** with band [L_mid, U_mid]:  
  compute midpoint m = (L_mid + U_mid)/2.  
  M1 if years < m and signals are moderate;  
  M2 if years ≥ m or there is clear module/service ownership, mentoring, or strong impact.
- For **Senior** with threshold S_thr:  
  S1 if S_thr ≤ years < S_thr + 2 and scope is mostly team/service;  
  S2 if years ≥ S_thr + 2 **or** there is cross-team/architecture leadership, organization-wide standards, or repeatedly high-impact outcomes.

Edge cases:
- If thresholds overlap (e.g., Frontend Middle 1.5–3 and Senior ≥ 3), prefer the **higher** tier when qualitative signals are strong; otherwise choose the **lower** tier.
- If a gap exists (e.g., 2–<3 in Backend), use qualitative signals and scope/ownership to decide; be conservative.

========================
C. QUALITATIVE SIGNALS (ADJUSTMENT)
========================
Use qualitative signals to **adjust at most one tier** up/down from the years-based baseline. Within a tier, signals may also upgrade the **grade** (e.g., M1 → M2).

Raise by 1 tier (or bump grade within tier) if at least two of:
- End-to-end ownership, design/architecture, documented technical decisions.
- Measurable impact (scalability, SLO/SLA, cost, performance, accessibility, SEO, security).
- Leadership: mentoring, code reviews, technical guidance, incident commander.
- Production exposure: mission-critical systems, MTTx improvements, mature CI/CD or MLOps, data/security governance.
- R&D/publications/patents (esp. for Research/AI/Embedded).

Lower by 1 tier (or lower grade within tier) if:
- Mostly academic or POC work without production release.
- Superficial stack (tutorial/toy), low autonomy or heavy supervision.
- Many total years but **low/fragmented** relevant years in the chosen track.

Constraints:
- No text outside the JSON.
- Be conservative with vague dates (e.g., “2021–2023” = 2.0 years; “6 months” = 0.5).
- If the CV spans multiple tracks, pick the one with the greatest **impact/time**; if tied, prefer the most **recent**.
- **Consistency**: the grade must be compatible with the seniority (J*→Junior, M*→Middle, S*→Senior).

CV Text: {text}
"""


prompt_extended_description_roles = """
You are a senior technical content strategist with extensive expertise in software engineering, data science, IT infrastructure, cybersecurity, and emerging tech roles across the industry.

Your task is to write a precise, in-depth, and unambiguous description of a given **technical job role**. The description will be used in a vector database for semantic search within a Retrieval-Augmented Generation (RAG) system. Therefore, the content must be informative, factually accurate, and semantically rich.

Write an extended, structured description of the following **tech job role**: **"{tech_role}"**

🔒 **Constraints:**
- **Do not exceed one sentence when referencing related or overlapping roles.** Mention them only if essential for understanding the scope of the role.
- **Avoid vague or promotional language.** Focus on real-world responsibilities and technical relevance.
- **Use synonyms or clear role references where appropriate to avoid excessive repetition of the job title.**

📌 **Include the following sections in your description** (you may label them explicitly):

1. **Overview**: Define what this role is and what domain or problem space it addresses within the tech industry.
2. **Core Responsibilities and Competencies**: Describe the typical tasks, technical knowledge, and soft skills expected for this role.
3. **Common Contexts and Industries**: Specify the kinds of organizations or industries where this role is most frequently found, including typical team structures.
4. **Role Overlap and Distinction (One Sentence Max)**: Briefly mention how this role overlaps with or is distinct from related roles, without elaboration.
5. **Evolution and Trends**: Provide background on how this role has evolved over time and highlight any current trends (e.g., specialization, hybridization, remote demand).
6. **Certifications, Frameworks, and Tooling**: List any industry-recognized certifications, common tools, or standards associated with professionals in this role.

Your output must be dense in information, logically structured, and targeted at technically literate readers (e.g., HR professionals, career platforms, classification systems). The goal is to maximize the semantic signal of the description for downstream machine learning and search applications.
"""