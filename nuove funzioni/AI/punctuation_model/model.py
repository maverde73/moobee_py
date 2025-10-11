# model.py — versione “graceful”
import os
import re
import unicodedata
import torch
from typing import List, Tuple
from transformers import pipeline

# ---------------- Normalizzazione testo ---------------- #
_PRIVATE_USE = re.compile(r"[\uE000-\uF8FF]")  # es. \uf4c5
_EMOJI = re.compile(
    "[" 
    "\U0001F300-\U0001FAD6"   # emoji varie
    "\U0001F1E6-\U0001F1FF"   # bandiere
    "\u2600-\u26FF"           # simboli misc
    "\u2700-\u27BF"           # dingbats
    "]+"
)
_WS_MULTI = re.compile(r"\s+")

def normalize_cv_text(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u00A0", " ")  # NBSP -> spazio
    s = s.replace("…", "...")
    s = s.replace("✉", " ")       # busta
    s = _PRIVATE_USE.sub(" ", s)  # area privata (es. \uf4c5)
    s = _EMOJI.sub(" ", s)        # emoji varie
    s = _WS_MULTI.sub(" ", s).strip()
    return s

class PunctuationModel:
    def __init__(
        self,
        model: str = "oliverguhr/fullstop-punctuation-multilang-large",
        batch_size: int = 8,
        verbose: bool = False,
    ):
        self.batch_size = batch_size
        self.verbose = verbose

        # evita warning dei tokenizers su thread paralleli
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        # pipeline HF (ner = token-classification)
        if torch.cuda.is_available():
            print("GPU disponibile")
            self.pipe = pipeline(
                task="ner",
                model=model,
                aggregation_strategy="none",
                device=0,
                torch_dtype=torch.float16,
            )
        else:
            print("GPU non disponibile")
            self.pipe = pipeline(
                task="ner",
                model=model,
                aggregation_strategy="none",
                torch_dtype=torch.float32,
            )

    # --- util --- #
    def preprocess(self, text: str) -> List[str]:
        """
        1) normalizza/bonifica testo,
        2) rimuove punteggiatura “libera” non numerica,
        3) split in parole (coerente con join ' '.join(...) nei chunk).
        """
        text = normalize_cv_text(text or "")
        text = re.sub(r"(?<!\d)[.,;:!?](?!\d)", "", text)
        return text.split()

    def overlap_chunks(self, lst, n, stride=0):
        """Yield chunk di lunghezza n con sovrapposizione=stride."""
        step = max(1, n - stride)
        for i in range(0, len(lst), step):
            yield lst[i : i + n]

    # --- core batching --- #
    def predict_batched(self, words: List[str], chunk_size: int = 230, overlap: int = 5) -> List[List]:
        """
        Restituisce [[word, label, score], ...] per l'intero testo,
        processando i chunk in batch sulla GPU.
        Gestione “graceful”:
          - nessun assert duro su clipping/mismatch
          - riallineo/padding se serve
        """
        if not words:
            return []

        if len(words) <= chunk_size:
            overlap = 0

        batches = list(self.overlap_chunks(words, chunk_size, overlap))
        # se l’ultimo batch è solo overlap, rimuovilo
        if len(batches) > 1 and len(batches[-1]) <= overlap:
            batches.pop()

        # testi per inferenza in batch
        texts = [" ".join(batch) for batch in batches]

        # inferenza (NO 'truncation' kwarg)
        all_results = self.pipe(texts, batch_size=self.batch_size)

        tagged_words: List[List] = []
        for batch_idx, batch in enumerate(batches):
            result = all_results[batch_idx] if batch_idx < len(all_results) else []
            local_overlap = 0 if batch_idx == len(batches) - 1 else overlap

            # mapping entity->parole per il sotto-testo del batch
            # NB: niente assert su clipping (result[-1]["end"] vs len(texts[batch_idx])).
            char_index = 0
            result_index = 0

            # processiamo solo la parte non-duplicata (senza tail overlappata)
            cut = len(batch) - local_overlap if len(batch) - local_overlap >= 0 else 0
            for word in batch[:cut]:
                char_index += len(word) + 1  # +1 per lo spazio inserito nel join

                # default: niente punteggiatura
                label = "0"
                score = 0.0

                # cammina sulle entities finché l'end supera l'indice corrente
                while result_index < len(result) and char_index > result[result_index].get("end", 10**12):
                    ent = result[result_index]
                    label = ent.get("entity", "0")
                    score = float(ent.get("score", 0.0))
                    result_index += 1

                tagged_words.append([word, label, score])

        # ---- Riallineo “graceful” a fine processo ---- #
        # Conteggio atteso:
        expected = len(words) if overlap == 0 or len(words) <= chunk_size else len(words) - overlap

        if self.verbose:
            print(f"[PunctuationModel] DEBUG lens (expected/tagged): {expected} / {len(tagged_words)}")

        if len(tagged_words) < expected:
            # pad neutro per arrivare al numero atteso
            deficit = expected - len(tagged_words)
            if self.verbose:
                print(f"[PunctuationModel] WARN: padding {deficit} token neutri")
            for w in words[len(tagged_words) : len(tagged_words) + deficit]:
                tagged_words.append([w, "0", 0.0])

        elif len(tagged_words) > expected:
            # trim in eccesso
            if self.verbose:
                print(f"[PunctuationModel] WARN: trimming {len(tagged_words) - expected} token")
            tagged_words = tagged_words[:expected]

        # Se il testo è lungo e abbiamo usato overlap, può restare la coda non taggata:
        if len(tagged_words) < len(words):
            if self.verbose:
                print(f"[PunctuationModel] INFO: final padding tail {len(words) - len(tagged_words)}")
            for w in words[len(tagged_words) :]:
                tagged_words.append([w, "0", 0.0])

        return tagged_words

    def prediction_to_text(self, prediction: List[List]) -> str:
        result: List[str] = []
        for word, label, _ in prediction:
            if label == "0":
                result.append(word)
            elif label in ".,?-:":
                if result:
                    result[-1] = result[-1] + label
                else:
                    result.append(label)  # edge case
            else:
                result.append(word)  # label sconosciuta -> fallback safe
        return " ".join(result).strip()

    # --- API alto livello --- #
    def restore_punctuation(self, text: str, chunk_size: int = 230, overlap: int = 5) -> str:
        words = self.preprocess(text)
        tagged = self.predict_batched(words, chunk_size=chunk_size, overlap=overlap)
        return self.prediction_to_text(tagged)

if __name__ == "__main__":
    m = PunctuationModel(batch_size=8, verbose=True)
    txt = "das , ist fies "
    print(m.restore_punctuation(txt))
