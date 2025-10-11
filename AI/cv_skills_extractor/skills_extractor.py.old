import re
import asyncio
from typing import List, Dict, Any, Optional
from AI.punctuation_model.model import PunctuationModel
from AI.core.AI_core_chat import AsyncSimpleChain
# Si assume che tu abbia:
# - PunctuationModel
# - AsyncSimpleChain (supporta outputstructured=True)

class SkillsExtractor:
    """
    Estrae skill/altro processando il testo in due modalità:

    A) use_punctuation_model=True (default):
       - ripristino punteggiatura
       - split in frasi (con whitelist estesa)
       - re-merge in macro-chunk <= max_chars

    B) use_punctuation_model=False:
       - no punctuation restore
       - chunk a parole di word_chunk_size con overlap=word_overlap

    In entrambi i casi, i macro-chunk vengono processati in parallelo
    con AsyncSimpleChain (output strutturato) e si ritorna la lista dei risultati.
    """

    # --- WHITELIST ABBREVIAZIONI (minuscole, normalizzate rimuovendo non [a-z0-9#+]) ---
    _ABBR_SET = {
        # IT titoli / onorificenze
        "sig", "sigg", "sigra", "signa", "spett", "gent", "illmo",
        "dott", "dottssa", "dr", "drssa", "prof", "profssa", "ing", "avv", "arch", "geom", "rag",

        # EN titoli comuni
        "mr", "mrs", "ms", "sr", "jr", "rev", "fr", "st",

        # forme societarie / aziendali
        "spa", "srl", "srls", "snc", "sas", "sasu", "pa", "sa", "ag", "gmbh", "oy", "ab",
        "inc", "corp", "co", "ltd",

        # comuni / redazionali
        "ecc", "etc", "es", "vs", "nb", "ps", "cf", "cfr", "no", "n",
        "ie", "eg", "al", "pp", "vol", "art", "cap", "pag", "piva",

        # mesi (it, abbreviati)
        "gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic",

        # paesi/organizzazioni
        "usa", "u.s", "uk", "u.k", "ue", "eu",

        # protocolli/formati frequenti che compaiono con punto
        "json", "xml",

        # orari
        "am", "pm",
    }

    # token tecnici spesso usati come SUFFISSI dopo un punto (per ricomporre x . js → x.js)
    _TECH_DOT_SUFFIX = {
        "js", "io", "net", "core", "render", "util", "list", "file",
        "path", "datetime", "dataframe", "protobuf", "land", "dom", "random"
    }

    # token tecnici spesso usati come PREFISSI prima del punto (riconosciuti per unione)
    _TECH_DOT_VENDOR = {
        "java", "google", "reactdom", "math", "pandas", "os", "datetime",
        "vb", "asp", "ironpython", "c", "c#", "c++",
        "node", "next", "nuxt", "vue", "express", "socket", "three", "babylon", "deno"
    }

    _TRAILING_CLOSERS = ')"\']»»)}]'

    def __init__(
        self,
        *,
        llm: Any,
        prompt_str: str,
        pydantic_class: type,
        parser: Optional[Any] = None,
        template_format: str = "f-string",
        # Modalità A
        max_chars: int = 2000,
        # Modalità B
        use_punctuation_model: bool = True,
        word_chunk_size: Optional[int] = None,
        word_overlap: int = 5,
        # Concorrenza / wiring
        concurrency: int = 4,
        chain_semaphore: Optional[asyncio.Semaphore] = None,
        punct_model_kwargs: Optional[Dict[str, Any]] = None,
    ) -> None:

        self.use_punctuation_model = use_punctuation_model
        self.max_chars = max_chars
        self.word_chunk_size = word_chunk_size
        self.word_overlap = word_overlap
        self._sem = asyncio.Semaphore(concurrency)

        # Chain (forzata strutturata)
        self.chain = AsyncSimpleChain(
            llm=llm,
            prompt_str=prompt_str,
            parser=parser,
            pydantic_class=pydantic_class,
            semaphore=chain_semaphore,
            outputstructured=True,
            template_format=template_format,
        )

        # PunctuationModel opzionale
        self.punct_model = None
        if self.use_punctuation_model:
            punct_model_kwargs = punct_model_kwargs or {}
            self.punct_model = PunctuationModel(**punct_model_kwargs)

        # Validazioni modalità B
        if not self.use_punctuation_model:
            if self.word_chunk_size is None or self.word_chunk_size <= 0:
                raise ValueError("Quando use_punctuation_model=False devi specificare word_chunk_size > 0.")
            if self.word_overlap < 0 or self.word_overlap >= self.word_chunk_size:
                raise ValueError("word_overlap deve essere >= 0 e < word_chunk_size.")

    # ---------------- utils comuni ---------------- #

    @staticmethod
    def _normalize_spaces(txt: str) -> str:
        return re.sub(r"\s+", " ", txt).strip()

    @staticmethod
    def _normalize_token_allow(tok: str) -> str:
        # minuscole + mantieni lettere, numeri, # e +
        return re.sub(r"[^a-z0-9\+#]", "", tok.lower())

    @classmethod
    def _sentence_ends_with_abbrev(cls, s: str) -> bool:
        tmp = s.rstrip()
        while tmp and tmp[-1] in cls._TRAILING_CLOSERS:
            tmp = tmp[:-1]
            tmp = tmp.rstrip()
        m = re.search(r"([A-Za-zÀ-ÖØ-öø-ÿ0-9#\+]+(?:\.[A-Za-zÀ-ÖØ-öø-ÿ0-9#\+]+)*)\.$", tmp)
        if not m:
            return False
        last_tok = m.group(1)  # es. 'Dott.ssa' / 'S.p.A' / 'e.g'
        norm = cls._normalize_token_allow(last_tok)
        return norm in cls._ABBR_SET

    # ---- nuova normalizzazione: ricomponi identificatori puntati spezzati ---- #
    @classmethod
    def _compact_dotted_identifiers(cls, text: str) -> str:
        # 1) casi con punto iniziale separato: ". NET" -> ".NET"
        text = re.sub(r"(?i)(^|[\s\(\[\{])\.\s*(net|io|js)\b", r"\1.\2", text)

        # 2) unisci token . token se riconosciuto come nome tecnico
        pat = re.compile(r"\b([A-Za-z0-9\+#][A-Za-z0-9\+#-]{0,50})\s*\.\s*([A-Za-z0-9\+#][A-Za-z0-9\+#-]{0,50})\b")

        def _repl(m: re.Match) -> str:
            t1, t2 = m.group(1), m.group(2)
            n1 = cls._normalize_token_allow(t1)
            n2 = cls._normalize_token_allow(t2)
            if (n1 in cls._TECH_DOT_VENDOR) or (n2 in cls._TECH_DOT_SUFFIX) or (n2 in cls._TECH_DOT_VENDOR) or (n1 in cls._TECH_DOT_SUFFIX):
                return f"{t1}.{t2}"
            # di default lascia lo spazio intorno al punto intatto
            return f"{t1} . {t2}"

        prev = None
        cur = text
        # ripeti finché non ci sono più cambiamenti (copre "java . util . List")
        for _ in range(5):
            prev = cur
            cur = pat.sub(_repl, cur)
            if cur == prev:
                break
        return cur

    @classmethod
    def _split_into_sentences(cls, text: str) -> List[str]:
        """
        Split su [.!?] + spazio, poi riunisce se la frase precedente finisce
        con abbreviazione whitelisted.
        Prima applica _compact_dotted_identifiers per evitare split errati.
        """
        text = cls._normalize_spaces(text)
        text = cls._compact_dotted_identifiers(text)
        if not text:
            return []

        parts = re.split(r"(?<=[\.!\?])\s+", text)
        sentences: List[str] = []
        for p in parts:
            if not sentences:
                sentences.append(p)
                continue
            prev = sentences[-1]
            if cls._sentence_ends_with_abbrev(prev):
                sentences[-1] = prev + " " + p
            else:
                sentences.append(p)

        return [s.strip() for s in sentences if s and s.strip()]

    @staticmethod
    def _pack_sentences(sentences: List[str], max_chars: int) -> List[str]:
        if max_chars <= 0:
            raise ValueError("max_chars deve essere > 0")

        chunks: List[str] = []
        cur: List[str] = []
        cur_len = 0

        for s in sentences:
            s_norm = s.strip()
            if not s_norm:
                continue
            add_len = len(s_norm) + (1 if cur else 0)
            if cur and (cur_len + add_len) > max_chars:
                chunks.append(" ".join(cur))
                cur = [s_norm]
                cur_len = len(s_norm)
            else:
                if cur:
                    cur.append(s_norm)
                    cur_len += 1 + len(s_norm)
                else:
                    cur = [s_norm]
                    cur_len = len(s_norm)

        if cur:
            chunks.append(" ".join(cur))
        return chunks

    @classmethod
    def _overlap_word_chunks(cls, text: str, n: int, overlap: int) -> List[str]:
        """
        Modalità B: chunk a parole con overlap.
        Applica _compact_dotted_identifiers prima di splittare in parole
        per evitare che 'Node . js' diventi due token.
        """
        text = cls._normalize_spaces(text)
        text = cls._compact_dotted_identifiers(text)
        words = re.findall(r"\S+", text)
        if not words:
            return []
        step = max(1, n - overlap)
        chunks: List[str] = []
        for i in range(0, len(words), step):
            chunk_words = words[i:i + n]
            if not chunk_words:
                break
            chunks.append(" ".join(chunk_words))
            if len(chunk_words) < n:
                break
        return chunks

    # ---------------- API pubblico ---------------- #

    async def process(
        self,
        text: str,
    ) -> List[Dict[str, Any]]:
        
        if self.use_punctuation_model:
            restored = self.punct_model.restore_punctuation(text)  # Modalità A
            sentences = self._split_into_sentences(restored)
            macro_chunks = self._pack_sentences(sentences, self.max_chars)
        else:
            # Modalità B
            macro_chunks = self._overlap_word_chunks(text, self.word_chunk_size, self.word_overlap)

        async def _worker(chunk_text: str, idx: int) -> Dict[str, Any]:
            async with self._sem:
                input_dict = {"text": chunk_text}
                return await self.chain(input_dict)

        tasks = [asyncio.create_task(_worker(ch, i)) for i, ch in enumerate(macro_chunks)]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return list(results)


# ---------------- Esempio d'uso ----------------
# llm = <tuo client LLM>
# prompt = "Estrai le skill dal testo seguente:\n{format_instructions}\n---\n{text}\n---"
# class MySchema(BaseModel):
#     skills: List[str]
# parser = PydanticOutputParser(pydantic_object=MySchema)
#
# # Modalità A (con punctuation model, split per frasi + max_chars)
# extractorA = SkillsExtractor(
#     llm=llm,
#     prompt_str=prompt,
#     pydantic_class=MySchema,
#     parser=parser,
#     max_chars=1200,
#     use_punctuation_model=True,
#     concurrency=8,
#     punct_model_kwargs={"model": "oliverguhr/fullstop-punctuation-multilang-large"},
# )
#
# # Modalità B (senza punctuation model, chunk a parole n=230 con overlap=5)
# extractorB = SkillsExtractor(
#     llm=llm,
#     prompt_str=prompt,
#     pydantic_class=MySchema,
#     parser=parser,
#     use_punctuation_model=False,
#     word_chunk_size=230,
#     word_overlap=5,
#     concurrency=8,
# )
#
# # Esecuzione:
# # results = await extractorA.process(testo, extra_inputs={"language": "it"})
# # results = await extractorB.process(testo, extra_inputs={"language": "it"})
