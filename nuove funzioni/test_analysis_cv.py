import asyncio
import json
from datetime import datetime
from pathlib import Path
from AI.cv_skills_extractor.cv_pipelines import AnalysisCV
from AI.config.config_chain import embeddings, llm_class,llm_desc,llm_vector, embeddings


analysis = AnalysisCV(
    llm_role=llm_class,
    llm_extract=llm_class,
    llm_desc=llm_desc,
    llm_vector=llm_vector,
    embeddings=embeddings,
    # collections
    collection_skills_name="extended_descriptions_skills",
    collection_roles_name="role_sub_role_vs",

    # skills: confronti contro il metadato "Skill"
    metadata_keys_skills=["Skill"],
    entity_key_skills="Skill",
    id_key_skills="id",  # esplicito

    # roles: confronti contro il metadato "sub_role", id del sub-role
    metadata_keys_roles=["sub_role"],
    entity_key_roles="sub_role",
    id_key_roles="id_sub_role",  # esplicito
)

# esempi d'uso
cv_text = '''Nazionalità: Italiana Data di nascita: 27/02/1993
Numero di telefono: (+39) 3808944235
Indirizzo e-mail: cristian.cirulli.93@gmail.com
 Whatsapp Messenger: Messenger - Cristian Cirulli
 Whatsapp Messenger: Whatsapp - +393808944235  Instagram: desmo_cris
 Facebook: https://www.facebook.com/cristian.cirulli
 Instagram: https://www.instagram.com/desmo_cris/
 Abitazione: Via Collatina, 102, 00177 Roma (Italia)
Software Developer Jr
Trionica srl [ 11/2022 – Attuale ]
Software Developer full stack.
Competenze back-end: Java, Spring, Spring Boot, Spring Security, pattern MVC, JPA, Tomcat, Maven, My SQL,
Competenze front-end: Angular, Angular Material, Typescript, Css, Html, Jsf, Primefaces.
Idee: Eclipse, Intellij, NetBeans.
Creazione di un’applicazione per la gestione di un pub.
Il dipendente ha la possibilità di loggarsi, inserire prodotti
in magazzino, visualizzarli e rimuoverli.
Gestione dei tavoli (inserimento, visualizzazione, cancellazione e
prenotazione), e gestione degli ordini (inserimento, visuali e cancellazione).
Programmatore Java Jr
Philmark Spa [ 07/2022 – 09/2022 ]
Competenze back-end: Java, Spring, Spring Boot, Spring Security, pattern MVC, JPA, Tomcat, Maven, My SQL,
Competenze front-end: Angular, Angular Material, Typescript, Css, Html.
Idee: Intellij, NetBeans.
Ho partecipato alla creazione di un piccolo sito web di appunti, dove l'utente si può registrare o loggare, può
creare un appunto, aggiungere dei tag (utilizzando le chips di angular material) salvarlo, modificarlo o cancellarlo.
L'utente può cercare un appunto tramite i tag e può renderlo pubblico o privato.
Rendendolo pubblico sarà
visibile a tutti nella home.
Fca Group, Mercedes Benz Italia, Officina Meccanica.
[ 02/2011 – 01/2022 ]
Diagnosi, riparazione e test veicoli.
Utilizzo di attrezzatura specifica.
ISTRUZIONE E FORMAZIONE
Diploma di Qualifica Professionale, Analista Programmatore
JTC - Java Training and Certification di Accademia Informatica [ 02/2022 – 09/2022 ]
Indirizzo: Roma (Italia)
Corso di formazione Java Training and Certification (JTC) con quattro unità di competenza (Modellazione requisiti
applicazioni informatiche, Progettazione tecnica applicazioni informatiche, Sviluppo applicazioni informatiche,
Convalida applicazioni informatiche) con Attestato della Regione Lazio.
Il programma comprende: Java, Spring, SpringBoot, Mvc, MySql, Angular, Typescript, Html, Css, Maven.
Abbiamo effettuato un project work finale che consisteva nel creare un sito di prenotazione stanza di albergo.
L'utente si può registrare e loggare, scegliere la tipologia di stanza, inserire le date e scegliere i servizi e quanti
ospiti avrà in stanza con lui (facendo riferimento sempre alla capienza massima della stanza).
cancellare o modificare una prenotazione
Master Restauratore Auto d'epoca
Accademia ED [ 06/2020 – 07/2020 ]
Recupero informazioni e certificazioni.
Restauro di interni ed esterni.
Mercedes-Benz Italia Spa [ 07/2012 – 07/2012 ]
Indirizzo: Roma (Italia)
Corso di introduzione al prodotto Mercedes svolto presso il centro di formazione tecnica di Mercedes-Benz Italia
Diploma Professionale Meccanico riparatore veicoli a motore
CNOS-FAP Teresa Gerini [ 09/2009 – 07/2012 ]
Indirizzo: Via Tiburtina 994, 00156 Roma (Italia)
Lingua madre: italiano
ASCOLTO B1 LETTURA B1 SCRITTURA B1
PRODUZIONE ORALE B1 INTERAZIONE ORALE B1
Buona conoscenza del linguaggio di programmazione Java / Angular Cli / Database: MySQL / IDE NetBeans /
IDE intellij / Spring / Spring Boot / Spring Security / spring MVC / Utilizzo Suite Microsoft Office / GhitHub /
Front-End / Back-End / JPA , Hibernate / Html / IDE: Eclipse / Apache/Tomcat / Apache Maven / CSS -
Livello Base / JSF PrimeFaces
Ottima competenza nel problem solving e nella gestione dello stress.
COMPETENZE COMUNICATIVE E INTERPERSONALI
Ottime competenze comunicative acquisite durante la mia esperienza lavorativa.
capacità relazionali con i colleghi e con i clienti, sono in grado di instaurare un rapporto di
fiducia tale così da poterli aiutare e consigliare al meglio.
HOBBY E INTERESSI
Fai da te
Avendo un' ottima manualità mi diverto a svolgere dei lavori di riparazione di vario genere come la manutenzione
del mio pc.
Mi diverto a giocare a videogiochi competitivi in team ma anche a single player più immersivi
Sono appassionato di tecnologia, a livello hardware e software, mi piace seguire tutte le nuove uscite dei vari
device come smartphone, componenti pc e console.
PATENTE DI GUIDA
Patente di guida:A2
Patente di guida:B
Autorizzo il trattamento dei miei dati personali presenti nel CV ai sensi dell’art.
13 d. lgs.
30 giugno 2003 n. 196 - “Codice
in materia di protezione dei dati personali” e dell’art.
13 GDPR 679/16 - “Regolamento europeo sulla protezione dei dati



'''



async def main():
    out = await analysis.run(cv_text)  # parallel=True è il default
    out_dir = Path("outputs")
    out_dir.mkdir(parents=True, exist_ok=True)
    fname = out_dir / f"analysis_out_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with fname.open("w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"Salvato in: {fname.resolve()}")

asyncio.run(main())
'''
# 2) Solo role
out_role = await analysis.run(cv_text, which="role")

# 3) Solo skills
out_skills = await analysis.run(cv_text, which="skills")

# 4) Entrambi ma sequenziale (prima skills, poi role)
out_seq = await analysis.run(cv_text, which="both", parallel=False, order=("skills", "role"))

# 5) Con timeout globale
out_timeout = await analysis.run(cv_text, timeout=60.0)

# 6) Sync (se ti serve lato script)
out_sync = analysis.run_sync(cv_text)
'''