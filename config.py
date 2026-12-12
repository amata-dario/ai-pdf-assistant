import os
from pathlib import Path

from dotenv import load_dotenv

# Legge il file .env (se esiste) e carica le variabili nella memoria del processo.
load_dotenv()

BASE_DIR = Path(__file__).parent
DOCS_DIR = BASE_DIR / "docs"          # cartella dove metterai i PDF da leggere
CHROMA_DIR = BASE_DIR / "chroma_db"   # cartella dove ChromaDB salverà il database locale
COLLECTION_NAME = "datasheets"        # nome della "tabella" dentro ChromaDB

CHUNK_SIZE = 1000     # lunghezza massima (in caratteri) di ogni blocco di testo
CHUNK_OVERLAP = 200   # caratteri ripetuti tra un blocco e il successivo
TOP_K = 8             # quanti blocchi di testo recuperare per ogni domanda

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")