# BioOracle (rag-ai-scientist)

**BioOracle** is an open-source, agentic framework for computational biology that combines a **Reinforcement Learning from Physical Feedback (RLPF)** loop with local RAG, MCP tools, and a reproducible validation pipeline. It validates protein sequences through physics-based Oracles (evolution naturalness, homology safety) and integrates with Cursor for AI-assisted workflows.

![BioOracle Pipeline](docs/biooracle-flow.gif)

*Pipeline flow: execution → rlpf_agent_loop (Oracles) → validation → reports → summary*

---

## What This Project Does

BioOracle helps you:

1. **Design and validate protein sequences** – Candidate sequences are run through Oracles that check naturalness (ESM2) and auto-immunity risk (homology to human proteome).
2. **Iterate with an agent loop** – When Oracles reject a sequence, an LLM proposes targeted mutations; the loop repeats until acceptance or max attempts.
3. **Search scientific knowledge** – A local RAG stack indexes papers, notes, and code for semantic search.
4. **Run a reproducible pipeline** – A scripted reliability loop orchestrates execution, RLPF, validation, reports, and corrections.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         RELIABILITY LOOP PIPELINE                            │
├─────────────────────────────────────────────────────────────────────────────┤
│  execution → rlpf_agent_loop → deterministic_validation → human_reports →   │
│  paper_drafts → cursor_rules → corrections → integration_summary             │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  RLPF AGENT LOOP (max 10 attempts)                                           │
│  ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────────┐  │
│  │ initial_seq  │───▶│ evaluate_evolution│───▶│ evaluate_systems         │  │
│  │ (config)     │    │ (ESM2 PLL)        │    │ (homology vs proteome)   │  │
│  └──────────────┘    └────────┬─────────┘    └────────────┬──────────────┘  │
│                               │ reject                     │ reject          │
│                               ▼                            ▼                 │
│                        ┌─────────────────────────────────────────────┐      │
│                        │ LLM: analyze error → targeted mutation       │      │
│                        │ → resubmit sequence                          │      │
│                        └─────────────────────────────────────────────┘      │
│                               │ both pass                                   │
│                               ▼                                             │
│                        final_sequence.txt → deterministic_validation        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Environment

```bash
python3 -m venv ~/mcp_env
source ~/mcp_env/bin/activate
pip install -r requirements.txt
pip install -r .cursor/requirements.txt
```

### 2. Optional: RAG (for semantic search over papers/notes)

```bash
bash .cursor/setup_rag.sh
python .cursor/index_documents.py --force
```

### 3. Run the full pipeline

```bash
./scripts/reliability_loop.sh
```

### 4. Start MCP server (for Cursor / AI tools)

```bash
bash .cursor/run_mcp_server.sh
```

---

## Core Components

### Pipeline: `scripts/reliability_loop.sh`

Orchestrates 8 stages. Use `--from` and `--until` to resume or truncate:

| Stage | Purpose |
|-------|---------|
| **execution** | Writes `observed_values.json` and `initial_sequence.txt` from config |
| **rlpf_agent_loop** | Runs sequence through Oracles; LLM retries on rejection (max 10 attempts) |
| **deterministic_validation** | Compares observed values to reference; produces `checks.json` |
| **human_reports** | Generates report bundles for inspection |
| **paper_drafts** | Updates LaTeX paper drafts from validation results |
| **cursor_rules** | Validates Cursor rules and smoke tests |
| **corrections** | Applies corrections from registry based on validation |
| **integration_summary** | Writes `runs/<run_id>/summary.json` |

```bash
./scripts/reliability_loop.sh --from rlpf_agent_loop --until deterministic_validation
```

### RLPF Agent Loop: `scripts/agent_loop.py`

- Reads `artifacts/initial_sequence.txt`
- Calls **evaluate_evolution** (ESM2 PLL) and **evaluate_systems** (homology)
- On rejection: uses LLM (Groq) to propose a new sequence; falls back to random mutation if no API key
- On acceptance: writes `final_sequence.txt` and updates `observed_values.json`
- Requires `GROQ_API_KEY` in `.cursor/.env` for LLM retries

### Oracles (physical constraint evaluators)

| Oracle | Script | MCP Tool | What it checks |
|--------|--------|----------|----------------|
| **Evolution** | `skills/oracle_evolution.py` | `evaluate_evolution` | ESM2 pseudo-log-likelihood; rejects if PLL below threshold |
| **Systems** | `skills/oracle_systems.py` | `evaluate_systems` | Homology vs human proteome; rejects if >70% identity (auto-immunity risk) |

### MCP Server: `.cursor/mcp_server.py`

Exposes tools for Cursor and other MCP clients:

| Tool | Purpose |
|------|---------|
| `query_analysis_knowledge` | Semantic search + optional LLM answer over indexed docs |
| `search_papers` | Search paper chunks |
| `retrieve_documents` | Raw nearest-neighbor chunks as JSON |
| `get_skill` | Return skill instructions from `.cursor/skills/` |
| **`evaluate_evolution`** | ESM2 PLL score or rejection message |
| **`evaluate_systems`** | Homology check or safety override message |

RAG tools require `rag_db`; Oracle tools work without it.

### RAG Stack

- **Indexer**: `rag/index_documents.py` (via `.cursor/index_documents.py`)
- **Sources**: `configs/references.yaml` – papers, proteome, docs, code
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (for text; not used for amino acid sequences)
- **Vector DB**: Chroma at `.cursor/rag_db`

---

## Directory Structure

```
.
├── configs/
│   ├── references.yaml          # RAG indexing sources
│   ├── initial_sequence.yaml     # Initial candidate for RLPF
│   ├── reference_values_2016.yaml
│   └── ...
├── data/biology/
│   ├── proteome/                 # FASTA files (human proteome, cancer antigens)
│   └── papers/                   # PDF, MD, TXT for RAG
├── skills/                       # BioOracle Oracles
│   ├── oracle_evolution.py        # ESM2 PLL
│   └── oracle_systems.py         # Homology check
├── scripts/
│   ├── reliability_loop.sh       # Pipeline orchestrator
│   ├── agent_loop.py             # RLPF agent
│   ├── write_initial_sequence.py
│   └── ...
├── validation/                   # Deterministic checks
├── corrections/                  # Correction registry
├── .cursor/
│   ├── mcp_server.py             # MCP server + tools
│   ├── run_mcp_server.sh
│   ├── index_documents.py
│   ├── rag_db/                   # Chroma (created by indexer)
│   ├── skills/                   # Markdown skills (rag-setup, etc.)
│   └── rules/
│       └── biooracle_agent.mdc   # BioOracle generation agent prompt
└── runs/<run_id>/
    ├── artifacts/                # initial_sequence.txt, final_sequence.txt, etc.
    ├── logs/
    └── summary.json
```

---

## Configuration

| File | Purpose |
|------|---------|
| `configs/initial_sequence.yaml` | `initial_sequence`: starting candidate for RLPF |
| `configs/references.yaml` | RAG sources, chunking, collection name |
| `.cursor/.env` | `GROQ_API_KEY`, `RAG_COLLECTION_NAME`, `PLL_THRESHOLD`, `PROTEOME_DIR`, etc. |

### Environment Variables (Oracles)

| Variable | Default | Purpose |
|----------|---------|---------|
| `PLL_THRESHOLD` | -100 | Evolution Oracle: reject if PLL below this |
| `HOMOLOGY_IDENTITY_THRESHOLD` | 70 | Systems Oracle: reject if identity % ≥ this |
| `PROTEOME_DIR` | `data/biology/proteome` | Path to FASTA files for homology |
| `HOMOLOGY_MAX_SEQUENCES` | 50000 | Max sequences to check (performance) |

---

## Biology Data

- **proteome/**: Human reference proteome, NY-ESO-1 (P78358), cancer/testis antigens
- **papers/**: Cancer immunology papers for RAG

Download refs:

```bash
./scripts/download_biology_refs.sh
```

---

## BioOracle Agent Rule

`.cursor/rules/biooracle_agent.mdc` defines the system prompt for the generation agent: validate sequences via `evaluate_evolution` and `evaluate_systems`, apply targeted mutations on rejection, and output the final validated sequence and score to `summary.json`.

---

## Licensing

- Open-source: **AGPL-3.0-or-later** (see `LICENSE`)
- Commercial: see `LICENSE-COMMERCIAL.md`

---

## Dependencies

- **Core**: PyYAML, scikit-learn, numpy, mcp
- **RAG**: langchain-*, chromadb, sentence-transformers
- **Oracles**: transformers, torch, biopython
- **LLM retries**: langchain-groq (optional, for agent_loop)

---

## Security

- Do not commit secrets (`.env`, API keys)
- Use `.cursor/.env.example` as template
- See `CONTRIBUTING.md` for contribution terms
