# Jenbina Installation Guide

The short version is the [Quick Start in README.md](README.md#quick-start). This page adds the details.

## Prerequisites

- **Python 3.10 or newer** (CI tests 3.10 and 3.13)
- **Git**
- **An OpenAI API key**
- **Google OAuth credentials** for the app's sign-in (see Step 3), unless you only run `run_heartbeat.py`
- For the Minecraft world only: **Java 21+** and **Node 18+** (see [minecraft/README.md](minecraft/README.md))

Neo4j is not needed. The hybrid memory code in `core/memory/` can use it, but nothing on the live path starts it; her memory lives in ChromaDB and SQLite under `jenbina_memory/`.

## Step 1: Clone and install

```bash
git clone https://github.com/motya770/jenbina
cd jenbina
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Step 2: Settings

Copy `.env.example` to `.env` and fill in at least `OPENAI_API_KEY`. Every setting is an environment variable; the full list with defaults is in [README.md, Settings](README.md#settings) and in CLAUDE.md's Environment Variables table.

`run_heartbeat.py` reads `.env` from the project root. The Streamlit app reads only the environment it is started with, so export the variables (or `set -a; source .env; set +a`) before starting it.

LangSmith tracing is optional (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` in `.env.example`).

## Step 3: Sign-in for the app

The app signs people in with Google. Provide the OAuth client either as `.google_credentials.json` in the project root or as the JSON text in `GOOGLE_CREDENTIALS_JSON`. Set `REDIRECT_URI` to the app's public URL in production (default `http://localhost:8501`).

## Step 4: Run her

Run everything from the project root; her data goes to `./jenbina_memory/`.

```bash
streamlit run core/app.py         # the app; her heart beats while it runs (or: python run_app.py)
python run_heartbeat.py           # or host her without a UI
python run_heartbeat.py --once    # take one beat and exit
```

Only one process can host her at a time: stop the app before starting `run_heartbeat.py`, and the other way round. Open http://localhost:8501 for the app.

To move her into the Minecraft world, set `JENBINA_WORLD=minecraft` after the one-time setup in [README.md, In Minecraft](README.md#in-minecraft) and [minecraft/README.md](minecraft/README.md).

## Step 5: Check the install

```bash
mkdir -p tests/jenbina_memory
python -m pytest tests/test_*.py -q
```

The unit tests need no API key or database.

## Troubleshooting

- **Vector memory errors mentioning `enable_truncation`**: `tokenizers` 1.x is installed. `pip install -r requirements.txt` pins `tokenizers<1`; reinstall from it.
- **"No Google credentials found"**: see Step 3.
- **"Jenbina is already living in another process"**: another app or `run_heartbeat.py` is hosting her; stop it.
- **Port 8501 in use**: `streamlit run core/app.py --server.port 8502`.
- **LLM not responding**: check `OPENAI_API_KEY` and your OpenAI credits; each call times out after `JENBINA_LLM_TIMEOUT_SECONDS` (default 60).

## Clearing her memory

```bash
python clear_memory.py      # empty the conversation memory collection
python clear_chromadb.py    # delete every ChromaDB collection
```

Both act on ChromaDB in `./jenbina_memory/` relative to the current directory, leave `users.db` alone, and cannot be undone.
