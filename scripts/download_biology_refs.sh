#!/usr/bin/env bash
# Download biology reference data for RAG indexing.
# Fetches NY-ESO-1 and related proteins from UniProt; optionally Human Reference Proteome subset.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="${REPO_ROOT}/data/biology"
PROTEOME_DIR="${DATA_DIR}/proteome"
PAPERS_DIR="${DATA_DIR}/papers"

mkdir -p "${PROTEOME_DIR}" "${PAPERS_DIR}"

# NY-ESO-1 and related cancer/testis antigens (UniProt accessions)
ACCESSIONS=(
  "P78358"   # CTAG1B - NY-ESO-1 / cancer-testis antigen 1B
  "Q9BT76"   # CTAG1A - cancer-testis antigen 1A (LAGE-1)
  "P43358"   # MAGEA1 - melanoma-associated antigen 1
  "P43360"   # MAGEA3 - melanoma-associated antigen 3
  "P43361"   # MAGEA4 - melanoma-associated antigen 4
)

echo "Downloading ${#ACCESSIONS[@]} proteins from UniProt..."
for acc in "${ACCESSIONS[@]}"; do
  out="${PROTEOME_DIR}/${acc}.fasta"
  if [[ -f "${out}" ]]; then
    echo "  Skipping ${acc} (already exists)"
  else
    echo "  Fetching ${acc}..."
    curl -sSf "https://rest.uniprot.org/uniprotkb/${acc}.fasta" -o "${out}" || true
  fi
done

echo "Biology refs ready in ${DATA_DIR}"
echo "Run: python rag/index_documents.py --config configs/references.yaml --output-dir .cursor/rag_db"
