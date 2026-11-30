# AgentChem Workbench

AgentChem is a local research desk for asking questions about documents and experiment tables. Its default model extracts text from the supplied sources. The browser shows the answer beside the passages returned by retrieval, along with their stable chunk identifiers. A CSV run records the selected file's name and SHA-256 fingerprint.

[Interactive frontend preview](docs/AgentChem-Preview.html) · [Windows setup and GitHub commands](docs/windows-quickstart.md) · [Architecture](docs/architecture.md) · [Offline design](docs/adr/0002-offline-first.md)

Open `docs/AgentChem-Preview.html` in a browser to explore two recorded runs offline. Choose **Lab notes** to jump from an answer to the matching source sentence. Choose **Experiment CSV** to inspect a calculation and its input file. The live app accepts your own questions and uploads.

## Run locally

Use Python 3.12 or 3.13. From the project root, run these commands in Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" pypdf
.\.venv\Scripts\python.exe -m agentchem.cli seed
.\.venv\Scripts\python.exe -m uvicorn agentchem.backend.app:app --host 127.0.0.1 --port 8000
```

Open [the research desk](http://127.0.0.1:8000). Each terminal uses the same local database when started in the same folder. You can also set `AGENTCHEM_DB_PATH` to an existing directory plus a filename. The local demo uses the bearer token `dev-token`. Set `AGENTCHEM_API_KEY` and use **API access** in the desk to supply a custom token. Initial package installation requires internet access.

## Reproduce a result

```powershell
.\.venv\Scripts\python.exe scripts\verify_restart.py --out .runtime\restart.json
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests scripts
```

The restart check seeds a temporary SQLite database once. Two fresh Python processes independently rebuild the in-memory search index and answer the same question with automatic seeding disabled. The check compares their answers, ordered citations and excerpts, then reads each stored passage by its identifier. The JSON retains the timings of both runs. Their elapsed times may differ.

## Try the research desk

- **Source library** lists indexed documents and accepts uploads. An identical file is recognized by its content hash. The four bundled files are illustrative sample data.
- **Research desk** accepts a question or a CSV. Try the example question about the lab notes. Open a source card to see its stored passage and source location. A match score describes the search engine's similarity measure.
- **Analyze a CSV** uses the file selected for that run. With `sample_data/experiments.csv`, the lowest `ic50_nm` is 12 for E5 and the highest is 9800 for E6. These are individual rows in the sample spreadsheet. The selected file is analyzed in memory, and its fingerprint travels with the exported answer.
- **Export JSON** saves the query, answer, agent ranking, trace, citations and timing. The first entry in the agent ranking is the one that ran. Agent scores are heuristics.
- **Metrics** shows request counts and timing for the current API process. Restarting the process resets these counters.

## Implementation

| Component | Responsibility |
| --- | --- |
| FastAPI and browser client | Serve the desk, validate requests and expose uploads, document lists, queries and metrics |
| SQLite | Keep document hashes, chunk IDs, source text, pages and sections on disk |
| Hashing embedder and NumPy | Build a lexical search index at startup and rank passages by similarity |
| Agent coordinator | Choose retrieval, tabular analysis, summarization or optional molecular analysis |
| Streamlit | Additional views for analytics, molecular input and architecture |

Use `pip install -e ".[ui]"` and `python -m streamlit run frontend/app.py` in the same environment for the Streamlit client. The FastAPI server must also be running. The optional `chem` extra enables RDKit and the `rag` extra installs FAISS and PDF support. API routes and request schemas are available at [the local API docs](http://127.0.0.1:8000/docs).

The default deployment is a single API worker with a local database. The search index is rebuilt on process startup. Multiple independent workers would need an index synchronization strategy. Improved page and section boundaries apply to newly ingested documents. Use a fresh demo database when comparing this release with an older import.

## Design references and next measurements

The evidence panel keeps source cards in retrieval order and expands the first passage. The palette and spacing draw on laboratory dashboard references, and the evidence interaction draws on research tools that let users inspect a supporting quote. [Pinterest Gestalt](https://github.com/pinterest/gestalt) · [Laboratory dashboard by George Railean](https://dribbble.com/shots/3029854-Laboratory-dashboard) · [Elicit's evidence workflow](https://support.elicit.com/en/articles/14759154-systematic-reviews-in-elicit)

For a larger corpus, measure startup time and memory against the number of indexed passages. For retrieval quality, label expected sources for a set of questions and count how often the expected passage appears first or in the first three results. These would extend the restart evidence available today.

## License

MIT. See [LICENSE](LICENSE).
