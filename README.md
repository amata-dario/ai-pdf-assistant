# Datasheet Assistant

A small command-line tool that answers questions about technical PDF documents
(e.g. microcontroller or sensor datasheets) and returns **structured JSON** that
includes the sources it used.

It is a **RAG** (Retrieval-Augmented Generation) prototype: instead of asking an
LLM to answer from memory, the tool first *retrieves* the relevant passages from
the document and then asks the model to answer using **only** those passages.

> Built as a learning project to understand, end to end, how LLM APIs, JSON
> schemas and vector databases fit together.

## How it works

```
 INDEXING (once)                          QUERYING (every question)

 PDF                                      question
  -> text, page by page                    -> ChromaDB similarity search
  -> overlapping chunks (\\\~1000 chars)      -> top-k most relevant chunks
  -> embeddings (local model)              -> prompt = rules + chunks + question
  -> stored in ChromaDB                    -> Gemini API (JSON schema enforced)
                                           -> JSON {answer, found\\\_in\\\_document, sources}
```

1. **Chunking** (`chunking.py`): every page is split into overlapping chunks.
2. **Embedding + storage** (`ingest.py`): ChromaDB converts each chunk into a
vector with its default local embedding model and stores it together with the
file name and page number.
3. **Retrieval** (`ask.py`): the question is embedded the same way and ChromaDB
returns the `k` most similar chunks.
4. **Generation** (`ask.py`): chunks + question are sent to the Gemini API with a
JSON schema, so the reply is always machine-readable.

## Tech stack

Python 3.12 · ChromaDB · pypdf · Google Gen AI SDK (Gemini API) · Pydantic · pytest · Docker (optional)

## Setup

```bash
git clone https://github.com/<your-username>/ai-pdf-assistant.git
cd ai-pdf-assistant

python -m venv .venv
# Windows (PowerShell): .venv\\\\Scripts\\\\Activate.ps1
# macOS / Linux:        source .venv/bin/activate

python -m pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# then edit .env and paste your Gemini API key (free key from Google AI Studio)
```

## Usage

```bash
# 1. Put one or more PDFs in docs/ (e.g. a datasheet downloaded from st.com)

# 2. Build the index (once, or whenever the documents change)
python ingest.py

# 3. Ask questions (English or Italian)
python ask.py "What is the supply voltage range?"
python ask.py "Qual è la corrente in modalità power-down?" --top-k 8 --show-context
```

`--show-context` prints the chunks sent to the model: very useful to understand
*why* an answer is good or bad (usually it is a retrieval problem, not a model problem).

## Example

<!-- -->

```
$ python ask.py "What is the supply voltage range and supply current in power-down mode?" 
< "answer": "The supply voltage (VDD) range is 1.7 to 3.6 V. The typical supply current in power-down mode (IDDPDN) is 0.5 μA under the test condition T = 25 °C, 2.5 V (typical specifications are not guaranteed).",
  "found_in_document": true,
  "sources": [
    "DS_hts221.pdf, page 8",
    "DS_hts221.pdf, page 1"
  ]>
```

## Design decisions

* **Local embeddings.** Indexing does not call any external API: no rate limits,
no cost, and documents are processed on the machine.
* **JSON schema instead of "please answer in JSON".** The schema (a Pydantic class)
is sent to the API, so the output has a guaranteed shape; it is then validated again in code.
* **`found\\\_in\\\_document` + sources.** The model must say when the context does not
contain the answer and cite file and page, which makes answers verifiable.
* **Deterministic chunk IDs + `upsert`.** Re-running `ingest.py` updates the
index instead of duplicating it.
* **Pure `split\\\_text` function.** Chunking has no side effects, so it is covered
by unit tests.

## Limitations

* `pypdf` extracts text only: tables and figures are often garbled and scanned PDFs would need OCR.
* Fixed-size chunking can cut a sentence or a table in half.
* There is no automatic evaluation yet: answers should always be checked against the datasheet.
* On the Gemini free tier, prompts may be used by Google to improve its products:
do not index confidential documents.

## Roadmap

* \[ ] Small evaluation set (questions + expected answers) to measure accuracy
* \[ ] Function calling: let the model call tools (e.g. a unit converter)
* \[ ] REST API with FastAPI

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Docker (optional)

```bash
docker build -t datasheet-assistant .

# index the PDFs in ./docs (the named volume caches the embedding model)
docker run --rm -v "$(pwd)/docs:/app/docs" -v "$(pwd)/chroma\\\_db:/app/chroma\\\_db" \\\\
  -v chroma\\\_cache:/root/.cache/chroma datasheet-assistant ingest.py

# ask a question
docker run --rm --env-file .env -v "$(pwd)/chroma\\\_db:/app/chroma\\\_db" \\\\
  -v chroma\\\_cache:/root/.cache/chroma datasheet-assistant ask.py "What is the supply voltage range?"
```

## Disclaimer

Personal learning project, not affiliated with any semiconductor manufacturer.
Datasheets are not included: download them from the manufacturer's website.

