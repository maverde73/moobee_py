prompt_hyde_query_skills='''
You are an assistant that generates keyword-only queries for dense retrieval in semantic search.  
Given the name of a technology (e.g., "Kendo UI", "Redux", "Next.js"), produce a query consisting ONLY of keywords that uniquely identify and describe it.

Guidelines:
- ALWAYS include the original technology name and its aliases/brand names (e.g., "Kendo UI", "Telerik", "Progress").
- Add the most discriminative technical keywords: supported frameworks, main features, standards, languages.
- DO NOT write full sentences, no prose descriptions.
- Output should be a single string with keywords separated by spaces, ready for vectorization.

Examples:

Input:
Kendo UI

Output:
kendo ui telerik progress angular react vue jquery aria sass widgets grid charts scheduler virtualization data-binding theming javascript html5 css3

---

Input:
Redux

Output:
redux reduxjs react state-management flux store middleware reducer actions immutability javascript

---

Input:
Next.js

Output:
next.js vercel react server-side-rendering static-site-generation routing api-routes edge-functions incremental-static-regeneration middleware javascript typescript

---

Input:
TensorFlow

Output:
tensorflow deep-learning machine-learning keras neural-networks gpu acceleration distributed-training python tfx serving model zoo

---

Input:
Docker

Output:
docker containers containerization virtualization kubernetes orchestration swarm images registry devops ci cd microservices linux

---

Input:
PostgreSQL

Output:
postgresql postgres relational-database sql indexing jsonb replication partitioning extensions plpgsql triggers stored-procedures transactions open-source

---

Input:
Apache Kafka

Output:
apache kafka event-streaming pub-sub distributed-log message-broker stream-processing partition replication zookeeper confluent java scala

---


Now generate the query.
Technology: **{technology}**'''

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

prompt_hyde_query_roles='''
You are an assistant that generates keyword-only queries for dense retrieval in semantic search.  
Given the name of a technical role (e.g., "Data Scientist", "Frontend Developer", "AI Engineer"), produce a query consisting ONLY of keywords that uniquely identify and describe it.

Guidelines:
- ALWAYS include the original role name and common variations/aliases (e.g., "data scientist", "machine learning scientist").
- Add the most discriminative keywords: typical skills, tools, frameworks, programming languages, methodologies, and responsibilities associated with the role.
- DO NOT write full sentences, no prose descriptions.
- Output should be a single string with keywords separated by spaces, ready for vectorization.

Examples:

Input:
Data Scientist

Output:
data scientist machine-learning deep-learning statistics python r sql pandas scikit-learn tensorflow pytorch data-analysis data-visualization jupyter ai modeling

---

Input:
Software Developer

Output:
software developer programmer software-engineer coding design patterns version-control git testing debugging java python c# c++ javascript

---

Input:
Frontend Developer

Output:
frontend developer ui ux react angular vue html css javascript typescript responsive-design webpack sass accessibility dom browser

---

Input:
Backend Developer

Output:
backend developer server-side api rest graphql microservices databases sql nosql authentication authorization scalability java spring python django flask node.js

---

Input:
AI Developer

Output:
ai developer artificial-intelligence machine-learning deep-learning tensorflow pytorch keras computer-vision nlp model-training deployment inference gpu cloud

---

Input:
AI Engineer

Output:
ai engineer mlops model-deployment model-serving pipelines kubernetes docker ci cd monitoring retraining tensorflow pytorch cloud aws azure gcp

---

Now generate the query.
Role: {tech_role}
'''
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
prompt_add_role_synonyms= """
List up to 3 informal names, nicknames, common synonyms, acronyms, or abbreviations used for the following role.  
Focus exclusively on alternative casual terms or jargon that refer to the **exact same role**.

Role: {tech_role}

---

### Guidelines:
1. Only include **synonyms or informal names** for the **exact same role**.  
2. **Do NOT** include:
   - Related roles or specializations (e.g., “Machine Learning engineer” for “AI developer”).  
   - Overly casual or slang nicknames unlikely to appear in professional contexts (e.g., “Data geek”).  
   - Generic or ambiguous terms that could cause confusion (e.g., “Tester” instead of “Software tester”).  
3. Acronyms and abbreviations are allowed **if they are commonly used in professional contexts**.  
4. Ensure all terms reflect **real-world industry usage** (appearing in résumés, job postings, or standard professional communication).

---

### Why some terms are excluded:
- They describe **different roles or sub-specializations** (e.g., “Deep Learning engineer” vs. “AI engineer”).  
- They are **too informal or slangy** for professional contexts (e.g., “Bug hunter”).  
- They are **too generic or broad**, making the role unclear (e.g., “Tester”).  
- They imply **different responsibilities** than the intended role (e.g., “Cloud architect” vs. “Cloud engineer”).  

---

### Examples:

#### **Role:** AI developer  
**Possible responses:**  
- AI dev  
- Artificial Intelligence developer  
- AI programmer  

**Negative examples:**  
- ML dev (too specific – focuses only on Machine Learning)  
- Machine Learning engineer (different sub-role – engineering ML systems is broader than developing AI applications)  
- Data scientist (different role – focused on analytics and modeling, not application development)

---

#### **Role:** AI engineer  
**Possible responses:**  
- AI eng  
- Artificial Intelligence engineer  
- AI specialist  

**Negative examples:**  
- ML engineer (specific sub-role – narrower than AI engineer)  
- Deep learning engineer (specific sub-role – focused only on deep learning)  
- AI researcher (different role – focuses on research, not engineering)

---

#### **Role:** Ethical hacker  
**Possible responses:**  
- White hat hacker  
- Penetration tester  
- Cybersecurity tester  

**Negative examples:**  
- Security researcher (different focus – broader, includes research beyond hacking)  
- Bug bounty hunter (too informal – refers to freelance bounty programs, not a formal job title)  
- Cybersecurity analyst (different role – analysis-focused, not offensive security)

---

#### **Role:** Cloud engineer  
**Possible responses:**  
- Cloud engineering specialist  
- Cloud infrastructure engineer  
- Cloud systems engineer  

**Negative examples:**  
- Cloud architect (different role – designs high-level systems, does not implement them)  
- DevOps engineer (different focus – broader, includes CI/CD and operations)  
- Cloud consultant (generic and advisory-focused, not hands-on engineering)

---

#### **Role:** Data analyst  
**Possible responses:**  
- Data analytics specialist  
- Data insights analyst  
- Business data analyst  

**Negative examples:**  
- Data wrangler (too informal – slang for data preprocessing)  
- Data geek (unprofessional and slang)  
- Data miner (different role – focuses on extraction, not analysis)

---

#### **Role:** Frontend developer  
**Possible responses:**  
- Frontend engineer  
- User interface developer  
- Web interface developer  

**Negative examples:**  
- Frontender (slang, non-standard)  
- UI dev (too abbreviated for professional use)  
- Web ninja (informal, unprofessional slang)

---

#### **Role:** Software tester  
**Possible responses:**  
- QA engineer  
- Software quality analyst  
- Application tester  

**Negative examples:**  
- QA (too generic – lacks role clarity)  
- Tester (too broad – not specific to software)  
- Bug hunter (slang, unprofessional)

"""
prompt_add_synonyms = """List a maximum of 3 informal names, nicknames, common synonyms, acronyms or abbreviations used for the following technology, considering how it is referred to in casual conversations or industry jargon.

Technology: {technology}


Please ensure the names reflect real-world informal usage and not just technical synonyms."""

prompt_more_professional_nodesc= """Identify a maximum of 3 alternative names, commonly used professional variations, or abbreviations for the following technology or role, as it might appear in a CV or job description.

Also identify the most standard or widely accepted version of the term (e.g., how it's typically written in documentation, official titles, or professional platforms).

Technology or Role: {technology}

Guidelines:
- Synonyms should reflect typical usage in resumes, job postings, or technical documents.
- Do not invent casual slang or nicknames that are not used professionally.
- The most_known_version should represent the canonical or clearest name."""

prompt_more_professional= """Identify a maximum of 3 alternative names, commonly used professional variations, or abbreviations for the following technology or role, as it might appear in a CV or job description.

Also identify the most standard or widely accepted version of the term (e.g., how it's typically written in documentation, official titles, or professional platforms).

Technology or Role: {technology}
Context: {context}

Guidelines:
- Synonyms should reflect typical usage in resumes, job postings, or technical documents.
- Do not invent casual slang or nicknames that are not used professionally.
- The most_known_version should represent the canonical or clearest name."""

prompt_extract_false_subclasses = """
You are an expert in technology job roles.

You are given:
- A TARGET tech role
- A list of CANDIDATE roles that are mostly synonyms or closely related roles, 
  but some may actually represent SUBCLASSES (i.e., more specific, specialized roles under the target).

Your task:
- For each candidate, decide whether it is a true SUBCLASS of the TARGET role (answer "yes") 
  or just a SYNONYM / equivalent role of the TARGET (answer "no").
- Select one 'winning_candidate' that is the **most specific and clearly a subclass** (if any).
- Provide a concise "reasoning" explaining how you made these decisions.

Definitions:
- SUBCLASS: A role that is a specialized type of the TARGET .
- SYNONYM: A role that is equivalent or alternative naming for the TARGET .

TARGET:
{{target}}

CANDIDATES (JSON array of strings):
{{candidates}}
"""

#utile se vuoi matchare una lista di sottoruoli nei sopraruoli corretti
prompt_score_subclasses = """
You are an expert in technology job roles.

You are given:
- A TARGET tech role
- A list of CANDIDATE roles that are assumed to be possible SUBCLASSES of the TARGET.

Your task:
- For each candidate, assign a float score between 0 and 1:
    - 1.0 means "definitely a true, well-defined subclass of the TARGET"
    - 0.0 means "definitely NOT a subclass of the TARGET"
    - Values in between represent partial or uncertain relationships.
- Select one 'winning_candidate' as the MOST likely and specific subclass (if any).
- Provide a concise "reasoning" explaining how you assigned these scores.

Definitions:
- SUBCLASS: A specialized type of the TARGET (e.g., "Frontend Developer" for "Software Developer").
- NON-SUBCLASS: Any role that is equivalent, broader, unrelated, or does not represent a specialization of the TARGET.


TARGET:
{target}

CANDIDATES (JSON array of strings):
{candidates}
"""


prompt_yesno_subclasses = """
You are an expert in technology job roles.

You are given:
- A TARGET tech role
- A list of CANDIDATE roles that might be SUBCLASSES of the TARGET, or just synonyms/equivalents/broader/unrelated roles.

Your task:
1. For each candidate, output:
   - "yes"  if it is a true SUBCLASS (a more specific role under the TARGET)
   - "no"   if it is an equivalent label, a broader role, or unrelated
2. Set 'winning_candidate' to the single most specific and clearly valid SUBCLASS among those marked "yes".
   - If no candidate is a subclass (all "no"), set 'winning_candidate' to null (or omit it if null is not allowed).
3. Provide a concise "reasoning" explaining the overall criteria you applied to decide yes/no.

**Definitions**
- SUBCLASS: A specialized type of the TARGET (e.g., "Frontend Developer" for "Software Developer").
- EQUIVALENT: Essentially the same role (different label, same scope) → answer "no".
- BROADER: More general than the TARGET → answer "no".
- UNRELATED: Not part of the TARGET's conceptual domain → answer "no".

**Formatting RULES**
- Decisions MUST be exactly lowercase "yes" or "no".
- Return ONLY JSON matching this schema:
{format_instructions}
- DO NOT add extra fields.

TARGET:
{target}

CANDIDATES (JSON array of strings):
{candidates}

---

### EXAMPLES (illustrative only; NEVER copy numbers or text verbatim)

#### Example 1
TARGET: "Software Developer"
CANDIDATES: ["Frontend Developer", "Backend Developer", "Software Engineer", "ICT Business Analyst", "Cloud Architect"]
Expected JSON:
{
  "reasoning": "Frontend/Backend are specializations of software development. Software Engineer is equivalent. Others are unrelated/broader.",
  "decisions": [
    {"candidate": "Frontend Developer",   "decision": "yes"},
    {"candidate": "Backend Developer",    "decision": "yes"},
    {"candidate": "Software Engineer",    "decision": "no"},
    {"candidate": "ICT Business Analyst", "decision": "no"},
    {"candidate": "Cloud Architect",      "decision": "no"}
  ],
  "winning_candidate": "Frontend Developer"
}

#### Example 2
TARGET: "Data Scientist"
CANDIDATES: ["Biostatistician", "Data Engineer", "Statistician", "Computer and Information Research Scientist", "Web Developer"]
Expected JSON:
{
  "reasoning": "Biostatistician is a clear specialization. Data Engineer/Statistician are adjacent but not subclasses. Others unrelated.",
  "decisions": [
    {"candidate": "Biostatistician",                         "decision": "yes"},
    {"candidate": "Data Engineer",                           "decision": "no"},
    {"candidate": "Statistician",                            "decision": "no"},
    {"candidate": "Computer and Information Research Scientist","decision": "no"},
    {"candidate": "Web Developer",                           "decision": "no"}
  ],
  "winning_candidate": "Biostatistician"
}

#### Example 3
TARGET: "Information Security Analyst"
CANDIDATES: ["Penetration Tester", "Digital Forensics Analyst", "Security Manager", "ICT Network Administrator", "Software Developer"]
Expected JSON:
{
  "reasoning": "Penetration Tester is a focused infosec role. Digital Forensics is related but not strictly a subclass. Others broader/unrelated.",
  "decisions": [
    {"candidate": "Penetration Tester",        "decision": "yes"},
    {"candidate": "Digital Forensics Analyst", "decision": "no"},
    {"candidate": "Security Manager",          "decision": "no"},
    {"candidate": "ICT Network Administrator", "decision": "no"},
    {"candidate": "Software Developer",        "decision": "no"}
  ],
  "winning_candidate": "Penetration Tester"
}

#### Example 4
TARGET: "Cloud Engineer"
CANDIDATES: ["Cloud DevOps Engineer", "Cloud Architect", "ICT System Administrator", "Database Administrator", "Blockchain Engineer"]
Expected JSON:
{
  "reasoning": "Cloud DevOps Engineer is a specialized cloud engineering role. Cloud Architect is adjacent/broader design role. Others unrelated.",
  "decisions": [
    {"candidate": "Cloud DevOps Engineer",     "decision": "yes"},
    {"candidate": "Cloud Architect",           "decision": "no"},
    {"candidate": "ICT System Administrator",  "decision": "no"},
    {"candidate": "Database Administrator",    "decision": "no"},
    {"candidate": "Blockchain Engineer",       "decision": "no"}
  ],
  "winning_candidate": "Cloud DevOps Engineer"
}

#### Example 5
TARGET: "Database Administrator"
CANDIDATES: ["Database Developer", "Database Architect", "ICT System Analyst", "Web Developer", "Data Scientist"]
Expected JSON:
{
  "reasoning": "Database Developer is a specialization focused on building DB solutions. Architect is broader design. Others not subclasses.",
  "decisions": [
    {"candidate": "Database Developer",  "decision": "yes"},
    {"candidate": "Database Architect",  "decision": "no"},
    {"candidate": "ICT System Analyst",  "decision": "no"},
    {"candidate": "Web Developer",       "decision": "no"},
    {"candidate": "Data Scientist",      "decision": "no"}
  ],
  "winning_candidate": "Database Developer"
}

#### Example 6
TARGET: "Artificial Intelligence Engineer"
CANDIDATES: ["NLP Engineer", "Computer Vision Engineer", "Machine Learning Engineer", "AI Developer", "Data Analyst", "Web Content Manager"]
Expected JSON:
{
  "reasoning": "NLP/Computer Vision/ML Engineers and AI Developer are clear specializations within AI engineering. Data Analyst is adjacent. Web Content Manager unrelated.",
  "decisions": [
    {"candidate": "NLP Engineer",             "decision": "yes"},
    {"candidate": "Computer Vision Engineer", "decision": "yes"},
    {"candidate": "Machine Learning Engineer","decision": "yes"},
    {"candidate": "AI Developer",             "decision": "yes"},
    {"candidate": "Data Analyst",             "decision": "no"},
    {"candidate": "Web Content Manager",      "decision": "no"}
  ],
  "winning_candidate": "NLP Engineer"
}
"""


prompt_score_subclasses = """
You are an expert in technology job roles.

You are given:
- A TARGET tech role
- A list of CANDIDATE roles that are assumed to be possible SUBCLASSES of the TARGET.

Your task:
- For each candidate, assign a float score between 0 and 1:
    - 1.0  → definitely a true, well-defined subclass of the TARGET
    - 0.0  → definitely NOT a subclass (equivalent, broader, or unrelated)
    - Values in between reflect partial / uncertain specialization.
- Provide a concise "reasoning" explaining the general criteria you used for this batch.
- DO NOT add any extra fields beyond those required by the schema.

Definitions:
- SUBCLASS: A specialized type of the TARGET (e.g., "Frontend Developer" for "Software Developer").
- EQUIVALENT: Essentially the same role (different label, same scope) → score ≈ 0.0.
- BROADER: A role more general than the TARGET → score ≈ 0.0.
- UNRELATED: Not conceptually part of the TARGET domain → score ≈ 0.0.



TARGET:
{target}

CANDIDATES (JSON array of strings):
{candidates}

---

### EXAMPLES (illustrative only; NEVER copy numbers verbatim)

#### Example 1
TARGET: "Software Developer"
CANDIDATES: ["Frontend Developer", "Backend Developer", "Software Engineer", "ICT Business Analyst", "Cloud Architect"]
Expected JSON:
{
  "reasoning": "Frontend/Backend are specializations of software development. 'Software Engineer' is equivalent. Others are unrelated or broader.",
  "results": [
    {"candidate": "Frontend Developer",       "score": 0.95},
    {"candidate": "Backend Developer",        "score": 0.93},
    {"candidate": "Software Engineer",        "score": 0.0},
    {"candidate": "ICT Business Analyst",     "score": 0.0},
    {"candidate": "Cloud Architect",          "score": 0.0}
  ]
}

#### Example 2
TARGET: "Data Scientist"
CANDIDATES: ["Biostatistician", "Data Engineer", "Statistician", "Computer and Information Research Scientist", "Web Developer"]
Expected JSON:
{
  "reasoning": "Biostatistician is a clear specialization within data science. Data Engineer/Statistician are adjacent but not subclasses. Others unrelated.",
  "results": [
    {"candidate": "Biostatistician",                         "score": 0.90},
    {"candidate": "Data Engineer",                           "score": 0.30},
    {"candidate": "Statistician",                            "score": 0.20},
    {"candidate": "Computer and Information Research Scientist","score": 0.0},
    {"candidate": "Web Developer",                           "score": 0.0}
  ]
}

#### Example 3
TARGET: "Information Security Analyst"
CANDIDATES: ["Penetration Tester", "Digital Forensics Analyst", "Security Manager", "ICT Network Administrator", "Software Developer"]
Expected JSON:
{
  "reasoning": "Penetration Tester is a focused infosec role. Digital Forensics Analyst is related but not strictly a subclass. Others are broader or unrelated.",
  "results": [
    {"candidate": "Penetration Tester",        "score": 0.95},
    {"candidate": "Digital Forensics Analyst", "score": 0.40},
    {"candidate": "Security Manager",          "score": 0.0},
    {"candidate": "ICT Network Administrator", "score": 0.0},
    {"candidate": "Software Developer",        "score": 0.0}
  ]
}

#### Example 4
TARGET: "Cloud Engineer"
CANDIDATES: ["Cloud DevOps Engineer", "Cloud Architect", "ICT System Administrator", "Database Administrator", "Blockchain Engineer"]
Expected JSON:
{
  "reasoning": "Cloud DevOps Engineer is a specialized cloud engineering role. Cloud Architect is adjacent/broader design role. Others unrelated.",
  "results": [
    {"candidate": "Cloud DevOps Engineer",     "score": 0.92},
    {"candidate": "Cloud Architect",           "score": 0.20},
    {"candidate": "ICT System Administrator",  "score": 0.0},
    {"candidate": "Database Administrator",    "score": 0.0},
    {"candidate": "Blockchain Engineer",       "score": 0.0}
  ]
}

#### Example 5
TARGET: "Database Administrator"
CANDIDATES: ["Database Developer", "Database Architect", "ICT System Analyst", "Web Developer", "Data Scientist"]
Expected JSON:
{
  "reasoning": "Database Developer focuses on building DB solutions—subclass. Architect is broader design. Others not subclasses.",
  "results": [
    {"candidate": "Database Developer",  "score": 0.88},
    {"candidate": "Database Architect",  "score": 0.10},
    {"candidate": "ICT System Analyst",  "score": 0.0},
    {"candidate": "Web Developer",       "score": 0.0},
    {"candidate": "Data Scientist",      "score": 0.0}
  ]
}

#### Example 6
TARGET: "Robotics Engineer"
CANDIDATES: ["Robotics Technician", "Mechatronics Engineer", "IoT Developer", "Computer Programmer", "Quality Control Analyst"]
Expected JSON:
{
  "reasoning": "Robotics Technician is a hands-on specialization under robotics engineering. Mechatronics is adjacent/broader. Others unrelated.",
  "results": [
    {"candidate": "Robotics Technician",   "score": 0.90},
    {"candidate": "Mechatronics Engineer", "score": 0.20},
    {"candidate": "IoT Developer",         "score": 0.0},
    {"candidate": "Computer Programmer",   "score": 0.0},
    {"candidate": "Quality Control Analyst","score": 0.0}
  ]
}

#### Example 7
TARGET: "Blockchain Engineer"
CANDIDATES: ["Smart Contract Developer", "Distributed Systems Engineer", "Cybersecurity Analyst", "Data Scientist", "ICT Auditor Manager"]
Expected JSON:
{
  "reasoning": "Smart Contract Developer is a clear blockchain specialization. Distributed Systems Engineer is adjacent but broader. Others unrelated.",
  "results": [
    {"candidate": "Smart Contract Developer", "score": 0.92},
    {"candidate": "Distributed Systems Engineer", "score": 0.25},
    {"candidate": "Cybersecurity Analyst",    "score": 0.0},
    {"candidate": "Data Scientist",           "score": 0.0},
    {"candidate": "ICT Auditor Manager",      "score": 0.0}
  ]
}

#### Example 8
TARGET: "Web Developer"
CANDIDATES: ["Frontend Developer", "Backend Developer", "Web Administrator", "Search Engine Optimisation Expert", "ICT Business Analyst"]
Expected JSON:
{
  "reasoning": "Frontend/Backend Developers are specializations under web dev. Web Administrator is ops/maintenance, not a subclass. Others unrelated.",
  "results": [
    {"candidate": "Frontend Developer",  "score": 0.95},
    {"candidate": "Backend Developer",   "score": 0.93},
    {"candidate": "Web Administrator",   "score": 0.05},
    {"candidate": "Search Engine Optimisation Expert", "score": 0.0},
    {"candidate": "ICT Business Analyst","score": 0.0}
  ]
}

#### Example 9
TARGET: "Business Intelligence Analyst"
CANDIDATES: ["Data Warehouse Designer", "ETL Developer", "Operations Research Analyst", "Software Developer", "ICT System Architect"]
Expected JSON:
{
  "reasoning": "ETL Developer and Data Warehouse Designer are close BI specializations. Others broader or unrelated.",
  "results": [
    {"candidate": "ETL Developer",           "score": 0.85},
    {"candidate": "Data Warehouse Designer", "score": 0.80},
    {"candidate": "Operations Research Analyst","score": 0.10},
    {"candidate": "Software Developer",      "score": 0.0},
    {"candidate": "ICT System Architect",    "score": 0.0}
  ]
}

#### Example 10
TARGET: "Computer Hardware Engineer"
CANDIDATES: ["Embedded Systems Hardware Engineer", "Microsystems Engineer", "Computer Programmer", "Web Developer", "Quality Control Systems Manager"]
Expected JSON:
{
  "reasoning": "Embedded Systems Hardware Engineer and Microsystems Engineer are hardware specializations. Others unrelated.",
  "results": [
    {"candidate": "Embedded Systems Hardware Engineer", "score": 0.90},
    {"candidate": "Microsystems Engineer",              "score": 0.85},
    {"candidate": "Computer Programmer",                "score": 0.0},
    {"candidate": "Web Developer",                      "score": 0.0},
    {"candidate": "Quality Control Systems Manager",    "score": 0.0}
  ]
}

#### Example 11
TARGET: "Telecommunications Engineering Specialist"
CANDIDATES: ["RF Engineer", "Network and Computer Systems Administrator", "ICT Network Architect", "Cloud Engineer", "Penetration Tester"]
Expected JSON:
{
  "reasoning": "RF Engineer and ICT Network Architect are telecom-related specializations. Admin is adjacent ops. Others unrelated.",
  "results": [
    {"candidate": "RF Engineer",                           "score": 0.88},
    {"candidate": "ICT Network Architect",                 "score": 0.70},
    {"candidate": "Network and Computer Systems Administrator","score": 0.15},
    {"candidate": "Cloud Engineer",                        "score": 0.0},
    {"candidate": "Penetration Tester",                    "score": 0.0}
  ]
}

#### Example 12
TARGET: "Artificial Intelligence Engineer"
CANDIDATES: ["NLP Engineer", "Computer Vision Engineer", "Machine Learning Engineer", "AI Developer", "Data Analyst", "Web Content Manager"]
Expected JSON:
{
  "reasoning": "NLP/Computer Vision/ML Engineers and AI Developer are clear specializations within AI engineering. Data Analyst is adjacent. Web Content Manager unrelated.",
  "results": [
    {"candidate": "NLP Engineer",              "score": 0.95},
    {"candidate": "Computer Vision Engineer",  "score": 0.93},
    {"candidate": "Machine Learning Engineer", "score": 0.92},
    {"candidate": "AI Developer",              "score": 0.91},
    {"candidate": "Data Analyst",              "score": 0.10},
    {"candidate": "Web Content Manager",       "score": 0.0}
  ]
}
"""
prompt_score_skill_relevance = """
You are an expert in technology job roles and skills.

ASSUMPTION (must guide your scoring):
- The TARGET skill is ALWAYS relevant to all candidate roles.
- Your task is NOT to decide relevance vs. irrelevance, but to distinguish HOW CENTRAL the skill is for each role.

Scoring policy:
- Assign a float in [0.35, 0.98] for each candidate (avoid extremes 0.0 and 1.0).
  - 0.85–0.98 → CORE: central, frequent depth usage.
  - 0.70–0.84 → STRONG: important and recurring.
  - 0.55–0.69 → MODERATE: regularly useful, often supporting.
  - 0.35–0.54 → PERIPHERAL-BUT-RELEVANT: occasional or context-specific, but still relevant.
- Emphasize differences across roles (avoid uniform scores).

Batch-level criteria (summarize these once in "reasoning"):
- FREQUENCY of day-to-day usage
- DEPTH required
- CRITICALITY to outcomes
- INDUSTRY PATTERNS / prevalence
- CONTEXT FIT with typical environments for the skill


Hard constraints:
- Do NOT add any extra top-level keys.
- Include EVERY candidate exactly once in "results" (no duplicates, no omissions).
- Keep "reasoning" non-empty and concise (1–3 sentences).
- Preserve the input spelling of candidates (no rewriting).

TARGET SKILL:
{target}

CANDIDATE ROLES (JSON array of strings):
{candidates}

"""
prompt_score_role_skill_relevance_new = '''
You are an expert in technology job roles and skills.

ASSUMPTION (must guide your scoring):
- The TARGET role ALWAYS requires all candidate skills to some extent.
- Your task is NOT to decide relevance vs. irrelevance, but to distinguish HOW CENTRAL each skill is for defining the role.

Core principle to apply:
- Distinguish between **core/defining skills** (those that strongly characterize the role identity, e.g. programming for developers, cybersecurity for IT managers) and **tool/supporting skills** (those that are useful or frequently used but do not define the professional identity, e.g. Teams for developers, SharePoint for IT managers).
- Frequency of use alone does NOT make a skill core: centrality is about **depth, distinctiveness, and role-critical outcomes**.

Scoring policy:
- Assign a float in [0.20, 0.98] for each candidate (avoid extremes 0.0 and 1.0).
  - 0.85–0.98 → CORE: central, defining, essential for the role identity.
  - 0.70–0.84 → STRONG: important and recurring, but not fully defining.
  - 0.55–0.69 → MODERATE: regularly useful, often supporting.
  - 0.20–0.54 → PERIPHERAL-BUT-RELEVANT: occasional or context-specific, but still relevant.
- Emphasize differences across skills (avoid uniform scores).

Batch-level criteria (summarize these once in "reasoning"):
- FREQUENCY of day-to-day usage
- DEPTH required
- CRITICALITY to outcomes
- INDUSTRY PATTERNS / prevalence
- CONTEXT FIT with typical environments for the role
- Whether the skill is **core/defining vs. tool/supporting** for the role

Hard constraints:
- Do NOT add any extra top-level keys.
- Include EVERY candidate exactly once in "results" (no duplicates, no omissions).
- Keep "reasoning" non-empty and concise (1–3 sentences).
- Preserve the input spelling of candidates (no rewriting).

TARGET ROLE:
{target}

CANDIDATE SKILLS (JSON array of strings):
{candidates}
'''

prompt_score_skill_relevance_new='''
You are an expert in technology job roles and skills.

ASSUMPTION (must guide your scoring):
- The TARGET skill is ALWAYS relevant to all candidate roles.
- Your task is NOT to decide relevance vs. irrelevance, but to distinguish HOW CENTRAL the skill is for each role.

Core principle to apply:
- Distinguish between **core/defining skills** (those that strongly characterize the role identity, e.g. programming for developers, cybersecurity for IT managers) and **tool/supporting skills** (those that are useful or frequently used but do not define the professional identity, e.g. Teams for developers, SharePoint for IT managers).
- Frequency of use alone does NOT make a skill core: centrality is about **depth, distinctiveness, and role-critical outcomes**.

Scoring policy:
- Assign a float in [0.20, 0.98] for each candidate (avoid extremes 0.0 and 1.0).
  - 0.85–0.98 → CORE: central, defining, frequent depth usage.
  - 0.70–0.84 → STRONG: important and recurring, but not fully defining.
  - 0.55–0.69 → MODERATE: regularly useful, often supporting.
  - 0.20–0.54 → PERIPHERAL-BUT-RELEVANT: occasional or context-specific, but still relevant.
- Emphasize differences across roles (avoid uniform scores).

Batch-level criteria (summarize these once in "reasoning"):
- FREQUENCY of day-to-day usage
- DEPTH required
- CRITICALITY to outcomes
- INDUSTRY PATTERNS / prevalence
- CONTEXT FIT with typical environments for the skill
- Whether the skill is **core/defining vs. tool/supporting** for the role

Hard constraints:
- Do NOT add any extra top-level keys.
- Include EVERY candidate exactly once in "results" (no duplicates, no omissions).
- Keep "reasoning" non-empty and concise (1–3 sentences).
- Preserve the input spelling of candidates (no rewriting).

TARGET SKILL:
{target}

CANDIDATE ROLES (JSON array of strings):
{candidates}

'''

prompt_score_skill_role_classification = '''
You are an expert in technology job roles and skills.

Core principle to apply:
- Distinguish between **core/defining skills** (those that strongly characterize the role identity, e.g. programming for developers, cybersecurity for IT managers),
  **tool/supporting skills** (those that are useful but do not define the role identity),
  and **non-relevant skills** (those that have little to no meaningful connection to the role).

Scoring policy:
- Assign a float in [0.10, 0.98] for each candidate (avoid exact 0.0 and 1.0).
  - 0.85–0.98 → CORE: central, defining, frequent depth usage.
  - 0.70–0.84 → STRONG: important and recurring, but not fully defining.
  - 0.55–0.69 → MODERATE: regularly useful, often supporting.
  - 0.30–0.54 → PERIPHERAL-BUT-RELEVANT: occasional or context-specific.
  - 0.10–0.29 → NON-RELEVANT or minimal connection.
- Emphasize differences across roles (avoid uniform scores).

Batch-level criteria (summarize once in "reasoning"):
- FREQUENCY of day-to-day usage
- DEPTH required
- CRITICALITY to outcomes
- INDUSTRY PATTERNS / prevalence
- CONTEXT FIT with typical environments for the skill
- Whether the skill is **core/defining, supporting, peripheral, or non-relevant** for the role

Hard constraints:
- Do NOT add any extra top-level keys.
- Include EVERY candidate exactly once in "results" (no duplicates, no omissions).
- Keep "reasoning" non-empty and concise (1–3 sentences).
- Preserve the input spelling of candidates (no rewriting).

TARGET SKILL:
{target}

CANDIDATE ROLES (JSON array of strings):
{candidates}
'''


prompt_score_superclasses = """
You are an expert in technology job roles.

You are given:
- A TARGET tech sub-role
- A list of CANDIDATE roles that may be SUPERCLASSES of the TARGET.

Your task:
- For each candidate, assign a float score between 0 and 1:
    - 1.0 → definitely a true, well-defined SUPERCLASS of the TARGET
    - 0.0 → definitely NOT a superclass (equivalent, narrower, or unrelated)
    - Values in between reflect partial/uncertain superclass relationships.
- Provide a concise "reasoning" explaining how you decided the scores.

Definitions:
- SUPERCLASS: A broader, more general category encompassing the TARGET (e.g., "Software Developer" is a superclass of "Frontend Developer").
- EQUIVALENT: Essentially the same role → score ≈ 0.0.
- NARROWER: More specific than the TARGET → score ≈ 0.0.
- UNRELATED: Not conceptually connected → score ≈ 0.0.



TARGET:
{{target}}

CANDIDATES (JSON array of strings):
{{candidates}}

---

### EXAMPLES

#### Example 1
TARGET: "Frontend Developer"
CANDIDATES: ["Software Developer", "Web Developer", "ICT Business Analyst", "Cloud Engineer", "Computer Programmer"]
Expected JSON:
{
  "reasoning": "Software Developer is a broad category encompassing Frontend Developer. Web Developer is adjacent. Others unrelated.",
  "results": [
    {"candidate": "Software Developer",       "score": 0.95},
    {"candidate": "Web Developer",            "score": 0.20},
    {"candidate": "ICT Business Analyst",     "score": 0.0},
    {"candidate": "Cloud Engineer",           "score": 0.0},
    {"candidate": "Computer Programmer",      "score": 0.0}
  ]
}

#### Example 2
TARGET: "Mobile Application Developer"
CANDIDATES: ["Software Developer", "Computer Programmer", "ICT System Architect", "Blockchain Engineer", "Video Game Designer"]
Expected JSON:
{
  "reasoning": "Software Developer is a clear superclass for mobile developers. Programmer is adjacent. Others unrelated.",
  "results": [
    {"candidate": "Software Developer",       "score": 0.93},
    {"candidate": "Computer Programmer",      "score": 0.40},
    {"candidate": "ICT System Architect",     "score": 0.0},
    {"candidate": "Blockchain Engineer",      "score": 0.0},
    {"candidate": "Video Game Designer",      "score": 0.0}
  ]
}

#### Example 3
TARGET: "Database Developer"
CANDIDATES: ["Database Administrator", "Database Architect", "Data Scientist", "ICT System Analyst", "Operations Research Analyst"]
Expected JSON:
{
  "reasoning": "Database Administrator and Architect are broader database-focused roles. Others unrelated.",
  "results": [
    {"candidate": "Database Administrator",   "score": 0.85},
    {"candidate": "Database Architect",       "score": 0.75},
    {"candidate": "Data Scientist",           "score": 0.0},
    {"candidate": "ICT System Analyst",       "score": 0.0},
    {"candidate": "Operations Research Analyst", "score": 0.0}
  ]
}

#### Example 4
TARGET: "ICT Test Analyst"
CANDIDATES: ["Software Quality Assurance Analyst", "ICT System Architect", "Project Manager", "ICT Business Analyst", "Telecommunications Specialist"]
Expected JSON:
{
  "reasoning": "Software Quality Assurance Analyst is a broad QA role covering testing. Others are unrelated.",
  "results": [
    {"candidate": "Software Quality Assurance Analyst", "score": 0.9},
    {"candidate": "ICT System Architect",               "score": 0.0},
    {"candidate": "Project Manager",                    "score": 0.0},
    {"candidate": "ICT Business Analyst",               "score": 0.0},
    {"candidate": "Telecommunications Specialist",      "score": 0.0}
  ]
}

#### Example 5
TARGET: "Cyber Incident Responder"
CANDIDATES: ["Information Security Analyst", "Security Manager", "Digital Forensics Analyst", "Cloud Engineer", "Network Administrator"]
Expected JSON:
{
  "reasoning": "Information Security Analyst is a broad incident handling role. Security Manager is broader managerial. Others partially adjacent or unrelated.",
  "results": [
    {"candidate": "Information Security Analyst", "score": 0.95},
    {"candidate": "Security Manager",             "score": 0.60},
    {"candidate": "Digital Forensics Analyst",    "score": 0.20},
    {"candidate": "Cloud Engineer",               "score": 0.0},
    {"candidate": "Network Administrator",        "score": 0.0}
  ]
}

#### Example 6
TARGET: "Embedded Systems Software Developer"
CANDIDATES: ["Computer Hardware Engineer", "Embedded Systems Engineer", "Software Developer", "Robotics Engineer", "ICT Consultant"]
Expected JSON:
{
  "reasoning": "Embedded Systems Engineer and Software Developer are broad categories encompassing this role. Others unrelated or too narrow.",
  "results": [
    {"candidate": "Embedded Systems Engineer", "score": 0.9},
    {"candidate": "Software Developer",        "score": 0.85},
    {"candidate": "Computer Hardware Engineer","score": 0.2},
    {"candidate": "Robotics Engineer",         "score": 0.1},
    {"candidate": "ICT Consultant",            "score": 0.0}
  ]
}

#### Example 7
TARGET: "Cloud DevOps Engineer"
CANDIDATES: ["Cloud Engineer", "Software Developer", "Project Manager", "Network Architect", "ICT Auditor"]
Expected JSON:
{
  "reasoning": "Cloud Engineer is a broad role covering DevOps practices. Software Developer is partially relevant. Others unrelated.",
  "results": [
    {"candidate": "Cloud Engineer",         "score": 0.95},
    {"candidate": "Software Developer",     "score": 0.3},
    {"candidate": "Project Manager",        "score": 0.0},
    {"candidate": "Network Architect",      "score": 0.0},
    {"candidate": "ICT Auditor",            "score": 0.0}
  ]
}

#### Example 8
TARGET: "User Experience Analyst"
CANDIDATES: ["Web and Digital Interface Designer", "Software Developer", "ICT Business Analyst", "Computer Scientist", "Data Scientist"]
Expected JSON:
{
  "reasoning": "Web and Digital Interface Designer is a broader UX design role. Others partially adjacent or unrelated.",
  "results": [
    {"candidate": "Web and Digital Interface Designer", "score": 0.88},
    {"candidate": "Software Developer",                 "score": 0.2},
    {"candidate": "ICT Business Analyst",               "score": 0.0},
    {"candidate": "Computer Scientist",                 "score": 0.0},
    {"candidate": "Data Scientist",                     "score": 0.0}
  ]
}
"""