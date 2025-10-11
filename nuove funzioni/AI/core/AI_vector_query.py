import asyncio
import json
from typing import Tuple, Union, List, Dict, Any, Optional
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel

from AI.core.AI_core_chat import AsyncSimpleChain
from AI.Rag.vector_search_retrieve import vector_search_retriever



class VectorQueryChain:
    """
    Gestisce due passi:
      1. genera la query HYDE con un LLM
      2. richiama il vector search (endpoint + index)
      3. (opzionale) invoca un secondo prompt d'estrazione contestuale

    Usa internamente due AsyncSimpleChain.

    Parameters
    ----------
    llm : ChatDatabricks
        Istanza del modello Databricks.
    prompt_hyde : str
        Prompt che trasforma il query utente in “hypothetical document”.
    prompt_extract : str | None
        Prompt che prende {query, <context_key>} e produce l'output finale.
        Se None la fase di estrazione viene saltata.
    
    collection_name : str
        Nome della collection.
    k : int
        Numero di documenti da recuperare.
    parser_extraction : PydanticOutputParser | None
        Parser esplicito per l'estrazione (se serve).
    pydantic_class_extraction : type[BaseModel] | None
        Classe Pydantic per output strutturato (se serve).
    semaphore : asyncio.Semaphore | None
        Limite di concorrenza condiviso tra tutti i passi.
    context_key : str
        Nome del campo usato nel prompt per passare il JSON di contesto.
        Default: "context_json".
    flag_hyde : bool
    Se True esegue HYDE prima del vector search; se False usa direttamente la query.
    """

    def __init__(
        self,
        *,
        llm: Any,
       
        prompt_extract: Optional[str],
        
        collection_name: str,
        embeddings:Any,
        
        k: int = 5,
        parser_extraction: Optional[PydanticOutputParser] = None,
        pydantic_class_extraction: Optional[type[BaseModel]] = None,
        semaphore: Optional[asyncio.Semaphore] = None,
        context_key: str = "context",
        metadata_keys: Optional[List[str]]=None,
        prompt_hyde:  Optional[str]=None,
        flag_hyde: bool = True,
        entity_key:Optional[str]=None,
        id_key:Optional[str]="id"              # <-- NEW
    ):
        self.k = k
        
        self.collection_name =collection_name
        self.embeddings=embeddings
        self.context_key = context_key
        self.flag_hyde = flag_hyde           # <-- NEW
        self.metadata_keys = metadata_keys
        self.id_key=id_key
        self.entity_key= entity_key
        self._sem = semaphore or asyncio.Semaphore(1)
        if prompt_hyde and not flag_hyde:
            raise ValueError("Valore di flag_hyde e prompt_hyde incompatibili: flag_hyde is False")
        elif flag_hyde and not prompt_hyde:
            raise ValueError("Valore di flag_hyde e prompt_hyde incompatibili: prompt_hyde e' vuoto")
        elif not prompt_hyde and not flag_hyde:
            pass
        else:
            # 1) chain HYDE
            self.hyde_chain = AsyncSimpleChain(
                llm=llm,
                prompt_str=prompt_hyde,
                outputstructured=False,
                semaphore=self._sem,
            )

        # 2) chain estrazione (facoltativa)
        self.extract_chain = None
        if prompt_extract is not None:
            self.extract_chain = AsyncSimpleChain(
                llm=llm,
                prompt_str=prompt_extract,
                parser=parser_extraction,
                pydantic_class=pydantic_class_extraction,
                outputstructured=True,
                semaphore=self._sem,
            )

    # --------------------------------------------------------- #
    # 2. API pubbliche                                          #
    # --------------------------------------------------------- #
    async def identifiers(self, query: str, *, use_hyde: Optional[bool] = None) -> List[Dict[str, Any]]:
        """
        Ritorna solo gli identifier dei k documenti.
        Se use_hyde è None, usa il flag di istanza (self.flag_hyde).
        """
        do_hyde = self.flag_hyde if use_hyde is None else use_hyde
        text = await self._hyde(query) if do_hyde else query
        vec = await self._vector_search(text)
        return vec["identifiers"]

    async def extract(self, item: str, query: str, *, use_hyde: Optional[bool] = None) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Pipeline: [HYDE opzionale] → vector search → estrazione contestuale.
        - item_id: identificatore logico (es. skill_name) usato come 'query' nel prompt quando HYDE è disattivo.
        - query: testo di input per HYDE/vector (es. Extended_Description).
        """
        if self.extract_chain is None:
            raise RuntimeError("prompt_extract non fornito; impossibile estrarre.")

        do_hyde = self.flag_hyde if use_hyde is None else use_hyde
        # --- HYDE opzionale + vector ---
        text_for_vs = await self._hyde(query) if do_hyde else query
        vec = await self._vector_search(text_for_vs)

        ctx_extract_list=[]


        if self.entity_key:
            if self.entity_key not in vec["identifiers"][0]:
                raise ValueError(f"La chiave {self.entity_key} non è nei metadati")
            else:
                for dict_el in  vec["identifiers"]:
                    ctx_extract_list.append(dict_el[self.entity_key])
        else:
            if not self.metadata_keys:
                raise  ValueError(f"Fornire uno tra metadata_keys o entity_key")
            elif len(self.metadata_keys)>1:
                raise  ValueError(f"Senza entity_key la lunghezza massima di  metadata_keys é 1")
            else:
                for dict_el in  vec["identifiers"]:
                    ctx_extract_list.append(dict_el[self.metadata_keys[0]])


        # --- JSON invece del join ---
        ctx_json = json.dumps(ctx_extract_list, ensure_ascii=False)

        payload = {
            "query": query if do_hyde else item,      # <-- come richiesto
            self.context_key: ctx_json,              # es. "context": "[...]"
        }
        result = await self.extract_chain(payload)
        return result, vec["identifiers"]

    __call__ = extract  # alias

    # --------------------------------------------------------- #
    # 3. helper privati                                         #
    # --------------------------------------------------------- #
    async def _hyde(self, query: str) -> str:
        res = await self.hyde_chain({"query": query})
        return res["content"]

    async def _vector_search(self, text: str) -> Dict[str, Any]:
        return await vector_search_retriever(
            
            
            collection_name=self.collection_name,
            embeddings = self.embeddings,
            k=self.k,
            query=text,
            semaphore=self._sem,
            columns= self.metadata_keys,
            id_key=self.id_key
        )