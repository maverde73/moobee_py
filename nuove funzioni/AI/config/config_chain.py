import asyncio, warnings
import os
from dotenv import load_dotenv
from AI.llm_factory import make_chat, make_embeddings
load_dotenv()



MODELS = {
    "desc":   "gpt-4.1-mini",
    "syn":    "gpt-4.1-mini",
    "class":  "gpt-4.1-mini",
    "tourn":  "gpt-4.1-mini",
    "vector": "gpt-4.1-mini",
    "extract":"gpt-4.1-mini",
    "role":"gpt-4.1-mini",
    "embeddings":"text-embedding-3-small"
}

llm_desc       = make_chat(MODELS["desc"],  temperature=0.0)
llm_syn        = make_chat(MODELS["syn"],   temperature=0.4)
llm_class      = make_chat(MODELS["class"], temperature=0.0)
llm_tournament = make_chat(MODELS["tourn"], temperature=0.0)
llm_vector  = make_chat(MODELS["vector"], temperature=0.0)
llm_extract = make_chat(MODELS["extract"], temperature=0.0)
llm_role = make_chat(MODELS["role"], temperature=0.0)

embeddings = make_embeddings(MODELS["embeddings"])

sem_desc  = asyncio.Semaphore(150)
sem_syn50 = asyncio.Semaphore(50)
sem_syn150= asyncio.Semaphore(150)
sem_cls   = asyncio.Semaphore(30)

sem_tournament_parallel_batch   = asyncio.Semaphore(10) # si puo aumentare se non si usa multitournament
sem_parallel_tournaments = asyncio.Semaphore(10) 
sem_async_chain_tournament = asyncio.Semaphore(150)

