import re
import torch
from transformers import pipeline

class PunctuationModel:
    def __init__(self, model="oliverguhr/fullstop-punctuation-multilang-large", batch_size=8):
        self.batch_size = batch_size
        # evita warning dei tokenizers su thread paralleli
        import os; os.environ["TOKENIZERS_PARALLELISM"] = "false"

        if torch.cuda.is_available():
            print("GPU disponibile")
            self.pipe = pipeline(
                task="ner",
                model=model,
                grouped_entities=False,
                device=0,                        # usa la prima GPU
                torch_dtype=torch.float16        # FP16 su GPU
            )
        else:
            print("GPU non disponibile")
            self.pipe = pipeline(
                task="ner",
                model=model,
                grouped_entities=False,
                torch_dtype=torch.float32        # CPU: resta FP32
            )

    # --- util ---
    def preprocess(self, text: str):
        # rimuove punteggiatura che non è parte di numeri
        text = re.sub(r"(?<!\d)[.,;:!?](?!\d)", "", text)
        return text.split()

    def overlap_chunks(self, lst, n, stride=0):
        """Yield chunk di lunghezza n con sovrapposizione= stride."""
        step = max(1, n - stride)
        for i in range(0, len(lst), step):
            yield lst[i:i + n]

    # --- core batching ---
    def predict_batched(self, words, chunk_size=230, overlap=5):
        """
        Restituisce [[word, label, score], ...] per l'intero testo,
        processando i chunk in batch sulla GPU.
        """
        if len(words) <= chunk_size:
            overlap = 0

        batches = list(self.overlap_chunks(words, chunk_size, overlap))
        # rimuovi ultimo batch se è più corto dell'overlap (non aggiunge info)
        if len(batches) > 1 and len(batches[-1]) <= overlap:
            batches.pop()

        # Prepara i testi da inferire in batch
        texts = [" ".join(batch) for batch in batches]

        # Esegui inferenza in batch (lista di liste di entità)
        # Nota: pipeline accetta list[str] e ritorna list[result]
        all_results = self.pipe(texts, batch_size=self.batch_size, truncation=False)

        tagged_words = []
        for batch_idx, batch in enumerate(batches):
            result = all_results[batch_idx]
            # In alcuni rari casi un batch senza entità ritorna []
            # Forziamo il controllo di clipping solo se abbiamo almeno 1 entity
            if result:
                assert len(texts[batch_idx]) == result[-1]["end"], \
                    "chunk size troppo grande: testo clippato dal tokenizer/model"

            local_overlap = 0 if batch_idx == len(batches) - 1 else overlap

            # cammina nel testo per mappare entity->parole (come nel tuo codice)
            char_index = 0
            result_index = 0
            for word in batch[:len(batch) - local_overlap]:
                char_index += len(word) + 1  # +1 per lo spazio che abbiamo messo in " ".join
                label = "0"
                score = 0.0
                while result_index < len(result) and char_index > result[result_index]["end"]:
                    label = result[result_index]["entity"]
                    score = result[result_index]["score"]
                    result_index += 1
                tagged_words.append([word, label, score])

        assert len(tagged_words) == (len(words) if len(words) <= chunk_size else len(words) - overlap), \
            "Mismatch tra parole taggate e input (controlla overlap/chunking)."

        # Se avevi tolto overlap nell'ultimo blocco, reintegra parole mancanti
        # quando il testo è lungo: qui aggiungiamo eventuali ultime 'overlap' parole
        # che non sono state etichettate nell’ultimo chunk (non necessario se overlap=0)
        if len(words) > chunk_size and overlap > 0:
            # tagged_words copre fino a len(words) - overlap
            # aggiungiamo gli ultimi 'overlap' come label neutra "0"
            remaining = words[len(tagged_words):]
            for w in remaining:
                tagged_words.append([w, "0", 0.0])

        return tagged_words

    def prediction_to_text(self, prediction):
        result = []
        for word, label, _ in prediction:
            if label == "0":
                result.append(word)
            elif label in ".,?-:":
                # attacca punteggiatura alla parola precedente
                if result:
                    result[-1] = result[-1] + label
                else:
                    result.append(label)  # edge case
            else:
                # label sconosciuta -> fallback spazio
                result.append(word)
        return " ".join(result).strip()

    # --- API alto livello ---
    def restore_punctuation(self, text, chunk_size=230, overlap=5):
        words = self.preprocess(text)
        tagged = self.predict_batched(words, chunk_size=chunk_size, overlap=overlap)
        return self.prediction_to_text(tagged)

if __name__ == "__main__":
    m = PunctuationModel(batch_size=8)
    txt = "das , ist fies "
    print(m.restore_punctuation(txt))