"""FASE 1 (si fa una volta sola): indicizzazione.

Legge i PDF nella cartella docs/, li spezza in chunk e li salva in ChromaDB,
il nostro database vettoriale. ChromaDB trasforma ogni chunk in un "embedding"
(una lista di numeri che rappresenta il SIGNIFICATO del testo) cosi' potremo
cercare per significato e non solo per parole identiche.

Uso:  python ingest.py
"""
from pathlib import Path

import chromadb
from pypdf import PdfReader

from chunking import split_text
from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, DOCS_DIR

BATCH_SIZE = 100  # quanti chunk mandiamo a Chroma per volta


def extract_pages(pdf_path: Path) -> list[tuple[int, str]]:
    """Restituisce una lista di (numero_pagina, testo) per le pagine che hanno testo."""
    reader = PdfReader(str(pdf_path))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""  # un PDF scansionato puo' dare None/vuoto
        if text.strip():
            pages.append((number, text))
    return pages


def build_records(pdf_path: Path) -> list[dict]:
    """Trasforma un PDF in una lista di record {id, text, metadata}."""
    records = []
    for page_number, page_text in extract_pages(pdf_path):
        for i, chunk in enumerate(split_text(page_text, CHUNK_SIZE, CHUNK_OVERLAP)):
            records.append(
                {
                    # id deterministico: rilanciare lo script AGGIORNA i chunk invece di duplicarli
                    "id": f"{pdf_path.stem}-p{page_number}-c{i}",
                    "text": chunk,
                    # i metadati ci servono dopo per citare file e pagina nella risposta
                    "metadata": {"source": pdf_path.name, "page": page_number},
                }
            )
    return records


def main() -> None:
    DOCS_DIR.mkdir(exist_ok=True)
    pdf_files = sorted(DOCS_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"Nessun PDF trovato in '{DOCS_DIR}'. Copia li' un datasheet e riprova.")
        return

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(COLLECTION_NAME)

    print("Nota: la prima volta Chroma scarica un piccolo modello di embedding (~80 MB). E' normale.")
    for pdf_path in pdf_files:
        records = build_records(pdf_path)
        print(f"{pdf_path.name}: {len(records)} chunk da indicizzare")
        for start in range(0, len(records), BATCH_SIZE):
            batch = records[start : start + BATCH_SIZE]
            # upsert = inserisci, oppure sostituisci se l'id esiste gia'
            collection.upsert(
                ids=[r["id"] for r in batch],
                documents=[r["text"] for r in batch],
                metadatas=[r["metadata"] for r in batch],
            )
            print(f"  {min(start + BATCH_SIZE, len(records))}/{len(records)}")

    print(f"Fatto. Chunk totali nel database: {collection.count()}")


if __name__ == "__main__":
    main()
