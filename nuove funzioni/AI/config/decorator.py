import functools
import AI.config.config_chain as config_chain  # importa i tuoi llm e semafori già istanziati

def inject_llm_models(func):
    """
    Decorator che inietta automaticamente gli LLM e i semafori
    definiti in config_chain come keyword arguments nella funzione decorata.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        injected = {
            "llm_desc": config_chain.llm_desc,
            "llm_syn": config_chain.llm_syn,
            "llm_class": config_chain.llm_class,
            "llm_tournament": config_chain.llm_tournament,
            "llm_vector": config_chain.llm_vector,
            "llm_extract":config_chain.llm_extract,
            "llm_role":config_chain.llm_role,
            "embeddings": config_chain.embeddings,

            "sem_desc": config_chain.sem_desc,
            "sem_syn50": config_chain.sem_syn50,
            "sem_syn150": config_chain.sem_syn150,
            "sem_cls": config_chain.sem_cls,

            "sem_tournament_parallel_batch": config_chain.sem_tournament_parallel_batch,
            "sem_parallel_tournaments": config_chain.sem_parallel_tournaments,
            "sem_async_chain_tournament": config_chain.sem_async_chain_tournament,
        }
        # kwargs espliciti dell'utente hanno precedenza
        injected.update(kwargs)
        return func(*args, **injected)
    return wrapper