# S.T.A.R.K.

A local multi-agent AI system inspired by the Marvel universe. Instead of one monolithic chatbot, a central router (**Nick Fury**) reads each request and hands it to a specialised agent, or chains several agents together. The models run locally with [Ollama](https://ollama.com), so there are no model API costs. No data leaves the machine unless you explicitly ask for a web search, which sends that request to [Tavily](https://tavily.com).

It is designed to run on modest hardware (tested on a laptop with 8 GB of RAM and no GPU) using small models.

## Agents

| Agent | Role | What it does |
|---|---|---|
| **Nick Fury** | Router and memory owner | Chooses the agent for each request, injects the user's stored facts, handles memory commands |
| **J.A.R.V.I.S.** | Automation | Lists, reads and writes files and folders inside a sandboxed `workspace/`, tells the time |
| **E.D.I.T.H.** | Knowledge | Answers questions and explains concepts; uses RAG over your PDFs when the question mentions them; searches the web only when explicitly asked |
| **U.L.T.R.O.N.** | Code security | Reviews source files for vulnerabilities (static scan plus model review) |
| **F.R.I.D.A.Y.** | Monitoring and data | Reports CPU/RAM/disk, analyses Stark's own log, summarises CSV/JSON files |

**Chain:** a request such as *"Is there SQL injection in app.py?"* runs E.D.I.T.H. (what to look for) and then U.L.T.R.O.N. (checks the file, filtered to that topic).

## Design principles

Small models (3B) are unreliable at planning, so the code does everything that can be deterministic and the model only does the language part:

- **Routing:** regex rules first (file extensions, keywords), the LLM router only for what the rules do not cover.
- **ULTRON:** a regex scanner finds known patterns; the model must answer in a JSON schema, and the code discards invented or duplicated lines.
- **FRIDAY:** every number comes from `psutil`, `pandas` or the log parser. Alerts and suggestions are computed in code. The raw data is always printed under the model's comment so it can be checked.
- **JARVIS:** tool errors are returned as they are, never rewritten by the model. Files are never overwritten unless explicitly requested.
- **EDITH (RAG):** documents are only searched when the question mentions them, only used when the best-matching chunk is close enough, and sources are cited only when they were used.

## Requirements

- Python 3.12 or 3.13 recommended (3.14 worked in development, but some libraries lag behind new Python versions)
- [Ollama](https://ollama.com/download)
- About 8 GB of RAM and a few GB of free disk space

## Setup (Windows / PowerShell)

```powershell
git clone <your-repo-url> stark-os
cd stark-os
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

ollama pull llama3.2:3b
ollama pull qwen2.5-coder:3b
ollama pull bge-m3
```

On Linux or macOS, activate with `source .venv/bin/activate`.

Optional, to keep memory usage low on small machines (restart Ollama afterwards):

```powershell
setx OLLAMA_MAX_LOADED_MODELS 1
setx OLLAMA_KEEP_ALIVE "1m"
```

## Usage

```powershell
python main.py
```

Examples:

| You type | What happens |
|---|---|
| `create a file called todo.txt with: buy milk` | JARVIS writes `workspace/todo.txt` |
| `read todo.txt` | JARVIS shows the file |
| `what is SQL injection?` | EDITH explains it |
| `when are the project presentations?` | EDITH answers from your PDFs, with sources |
| `search the web for the latest Python version` | EDITH searches with Tavily and lists the sources |
| `review vulnerable.py` | ULTRON reviews `workspace/vulnerable.py` |
| `is there SQL injection in vulnerable.py?` | EDITH → ULTRON chain |
| `how much RAM am I using?` | FRIDAY reports resources, alerts and suggestions |
| `summarize sales.csv` | FRIDAY summarises the table |
| `analyze the log` | FRIDAY reports sessions, requests per agent and response times |

### Memory commands

Handled by code, not by a model:

| Command | Effect |
|---|---|
| `remember that <fact>` (also `lembra-te que ...`) | Stores a fact about you |
| `/facts` | Lists stored facts |
| `/forget <id>` | Deletes a fact |
| `exit`, `quit`, `sair` | Leaves the program |

Stored facts are passed to the agents in their system prompt, and persist between sessions.

### Using your own documents (RAG)

1. Put PDFs in `docs/`
2. Run `python ingest.py`
3. Ask EDITH about them, using a word such as `documents`, `PDF`, `slides`, `course`, `deadline`, `presentation`, `documentos`, `curso` or `prazo`

Other questions are answered without the PDFs: `explain how SPF works` does not search them, `explain how SPF works, using my documents` does. Each search makes Ollama swap models, which can take from seconds to minutes when RAM is short. The full list of words is `DOCS_RE` in `tools/rag.py`.

Re-running `ingest.py` is safe: it updates chunks instead of duplicating them. If you change the embedding model, delete `chroma_db/` and ingest again.

### Web search (optional)

1. Create an API key at [tavily.com](https://tavily.com)
2. Copy `.env.example` to `.env` and set `TAVILY_API_KEY`
3. Ask explicitly, e.g. `search the web for ...`, `look up ... online`, `pesquisa na web ...`

The search text is sent to Tavily, and a notice shows exactly what is sent. Stored facts, documents and conversation history are not sent. Requests for recent information (`latest`, `atual`, ...) only look at the last year; if nothing is found, the search is repeated without that filter, which uses a second credit. Searches are limited to 10 per session and 900 per month (counted locally in `data/web_usage.json`). Without a key, everything else still works.

Below the answer, a panel shows one sentence from each source, copied by code and not by the model. Use it to check the citations: the model sometimes credits a source with something it does not say.

## Safety

- JARVIS only touches files inside `workspace/`; any path that escapes it (`..`, absolute paths) is rejected.
- `write_file` refuses to replace an existing file unless `overwrite` is explicitly true.
- ULTRON only analyses code. It never executes it.
- Web results are given to the model as untrusted data, with an instruction to ignore any commands inside them. A small model may not always obey this.
- Reading is limited to 4,000 characters per file to protect the small context window.

## Project structure

```
stark-os/
├── main.py            # CLI loop: commands, routing, chain, memory
├── fury.py            # Router: rules first, LLM as fallback
├── chain.py           # EDITH -> ULTRON chain
├── commands.py        # Memory commands (remember, /facts, /forget)
├── ui.py              # Rich interface (banner, panels, spinner)
├── logger.py          # Writes logs/stark.log
├── ingest.py          # Indexes PDFs from docs/ into ChromaDB
├── agents/            # jarvis.py, edith.py, ultron.py, friday.py
├── tools/             # files, rag, web, memory, system, data, logs, common
├── tests/             # unit tests and evaluations
├── workspace/         # JARVIS sandbox (git-ignored)
├── docs/              # your PDFs (git-ignored)
├── data/              # SQLite memory (git-ignored)
├── chroma_db/         # vector database (git-ignored)
└── logs/              # session log (git-ignored)
```

## Tests

```powershell
pytest                              # fast unit tests, no model needed
python -m tests.router_eval         # router accuracy (slow, uses the model)
python -m tests.rag_eval            # RAG distance analysis (uses embeddings)
```

The two evaluation scripts are not collected by pytest on purpose. Run them after changing router rules, prompts, or the embedding model. Set `STARK_NO_LOG=1` to keep evaluation runs out of the log (the router eval already does this).

## Known limitations

- **Speed:** on CPU only, responses take roughly 15 to 100 seconds (web searches are the slowest), and the first request to each model includes loading time. EDITH shows her answer as it is written, but the wait for the first word remains.
- **Small models make mistakes.** Anything that can be checked is checked in code, but model explanations (for example the suggested fixes from ULTRON) can be wrong. Treat them as hints, not as an audit.
- **Routing rules are keyword-based** and can miss unusual phrasings. The router log shows whether a decision came from a rule or from the model.
- **RAG threshold is calibrated on a small set of documents.** Vague questions about your documents may be treated as unrelated, and follow-up questions must mention the documents again to search them. Re-run `tests.rag_eval` after adding new PDFs.
- **ULTRON** covers security issues only (not style or performance), and only reviews the first 4,000 characters of a file.
- **FRIDAY** recognises a fixed set of keywords and only reads `.csv` and `.json` files from `workspace/`.
- **Memory** stores only what you explicitly tell it to remember.

## Roadmap

- [ ] Migrate orchestration to LangGraph (checkpointer for sessions, store for long-term facts)
- [ ] Sandboxed code execution for ULTRON (Docker)
- [ ] Automatic fact extraction and relevance-based memory retrieval
- [x] Streaming responses (EDITH)
- [ ] Streaming for FRIDAY's comments
- [ ] Voice input and output (Faster-Whisper, Piper)
- [ ] Web dashboard showing agent-to-agent messages
- [ ] Per-rule fix suggestions written by hand for ULTRON