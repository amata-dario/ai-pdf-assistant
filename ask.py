"""FASE 2 (si fa a ogni domanda): recupero + generazione (RAG).

1. RETRIEVAL: cerca in ChromaDB i chunk di testo piu' simili alla domanda.
2. GENERATION: manda domanda + chunk a Gemini, chiedendo la risposta in JSON.

Uso:  python ask.py "What is the supply voltage range?"
      python ask.py "Qual e' la corrente in standby?" --show-context
"""
import argparse
import json
import os
import sys

import chromadb
from google import genai
from pydantic import BaseModel, Field

from config import CHROMA_DIR, COLLECTION_NAME, GEMINI_MODEL, TOP_K


class Answer(BaseModel):
    """La FORMA (schema) che pretendiamo dalla risposta del modello.

    Pydantic trasforma questa classe in uno schema JSON che mandiamo all'API:
    il modello e' costretto a rispondere con esattamente questi campi.
    """

    answer: str = Field(description="Answer to the question, based ONLY on the provided context.")
    found_in_document: bool = Field(description="True if the context contains the answer, False otherwise.")
    sources: list[str] = Field(description="Passages used, formatted as 'filename, page N'.")


# Il prompt e' in inglese perche' i datasheet sono in inglese; il modello risponde
# comunque nella lingua della domanda grazie alla regola qui sotto.
PROMPT_TEMPLATE = """You are an assistant that answers questions about technical documents (datasheets).

Rules:
- Use ONLY the context below. Do not use outside knowledge.
- If the context does not contain the answer, set found_in_document to false and say so in the answer.
- Answer in the same language as the question.
- Keep numbers, units and operating conditions exactly as written in the context.

CONTEXT:
{context}

QUESTION:
{question}
"""


def retrieve(question: str, top_k: int) -> list[tuple[str, dict]]:
    """Cerca in ChromaDB i chunk piu' simili alla domanda (ricerca per significato)."""
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception:  # la collezione non esiste: non abbiamo ancora indicizzato nulla
        sys.exit("Database non trovato: esegui prima  python ingest.py")

    results = collection.query(query_texts=[question], n_results=top_k)
    # Chroma risponde con "liste di liste": una lista per ogni domanda inviata. Noi ne mandiamo una sola -> [0].
    hits = list(zip(results["documents"][0], results["metadatas"][0]))
    if not hits:
        sys.exit("Il database e' vuoto: esegui  python ingest.py  dopo aver messo un PDF in docs/")
    return hits


def build_context(hits: list[tuple[str, dict]]) -> str:
    """Unisce i chunk in un unico testo, etichettando ognuno con file e pagina."""
    parts = [f"[{meta['source']}, page {meta['page']}]\n{text}" for text, meta in hits]
    return "\n\n---\n\n".join(parts)


def ask_gemini(prompt: str) -> dict:
    """Chiama l'API di Gemini e restituisce la risposta come dizionario Python."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit("Manca GEMINI_API_KEY: copia .env.example in .env e inserisci la tua chiave.")

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=GEMINI_MODEL,
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": Answer.model_json_schema(),
        },
    )

    # output_text e' una STRINGA che contiene JSON. json.loads la trasforma in un dizionario.
    data = json.loads(interaction.output_text)
    # Controlliamo che i campi ci siano e abbiano il tipo giusto (altrimenti solleva un errore).
    Answer(**data)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question about your indexed datasheets.")
    parser.add_argument("question", help="the question, between quotes")
    parser.add_argument("--top-k", type=int, default=TOP_K, help="how many chunks to retrieve")
    parser.add_argument("--show-context", action="store_true", help="print the retrieved chunks (useful for debugging)")
    args = parser.parse_args()

    hits = retrieve(args.question, args.top_k)
    context = build_context(hits)
    if args.show_context:
        print("=== RETRIEVED CONTEXT ===\n" + context + "\n=========================\n")

    prompt = PROMPT_TEMPLATE.format(context=context, question=args.question)
    try:
        result = ask_gemini(prompt)
    except Exception as error:  # volutamente generico: vogliamo sempre un messaggio chiaro
        sys.exit(
            f"Errore nella chiamata all'API ({type(error).__name__}): {error}\n"
            "Suggerimenti: 429 = troppe richieste (aspetta un minuto); "
            "404 = nome modello non valido (controlla GEMINI_MODEL in .env); "
            "401/403 = chiave API errata."
        )

    # ensure_ascii=False mantiene lettere accentate e simboli (µ, °, Ω) leggibili
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
