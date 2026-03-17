# Biology Reference Data

This folder holds FASTA sequences and papers for RAG indexing. The indexer
semantic-searches this content so Cursor can answer biology questions.

## Contents

- **proteome/** – Human Reference Proteome subset or curated proteins (FASTA)
- **papers/** – NY-ESO-1 and cancer immunology papers (PDF, TXT, MD)

## Downloading Data

Run the download script from the repo root:

```bash
./scripts/download_biology_refs.sh
```

This fetches:
- NY-ESO-1 (CTAG1B, P78358) and related cancer/testis antigens from UniProt
- Optionally: a small Human Reference Proteome subset

## Adding Your Own

- Drop FASTA files (`.fasta`, `.fa`) into `proteome/`
- Drop papers (`.pdf`, `.md`, `.txt`) into `papers/`

Then re-run: `python rag/index_documents.py --config configs/references.yaml --output-dir .cursor/rag_db`
