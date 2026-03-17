#!/usr/bin/env python3
"""Systems Oracle: homology check against human proteome for auto-immunity risk."""

from __future__ import annotations

import os
from pathlib import Path

# Configurable: minimum identity (%) to trigger safety override
DEFAULT_IDENTITY_THRESHOLD = 70.0

# Configurable: max sequences to check (for performance with large proteomes)
DEFAULT_MAX_SEQUENCES = 50_000


def _get_proteome_dir() -> Path:
    raw = os.environ.get("PROTEOME_DIR", "")
    if raw:
        return Path(raw).expanduser().resolve()
    return Path(__file__).resolve().parent.parent / "data" / "biology" / "proteome"


def _get_identity_threshold() -> float:
    raw = os.environ.get("HOMOLOGY_IDENTITY_THRESHOLD", "")
    if raw:
        try:
            return float(raw)
        except ValueError:
            pass
    return DEFAULT_IDENTITY_THRESHOLD


def _iter_proteome_sequences(proteome_dir: Path, max_sequences: int):
    """Yield (seq_id, sequence) from all FASTA files in proteome_dir."""
    if not proteome_dir.exists():
        return
    count = 0
    for fasta_path in sorted(proteome_dir.glob("*.fasta")) + sorted(proteome_dir.glob("*.fa")) + sorted(proteome_dir.glob("*.faa")):
        if count >= max_sequences:
            break
        try:
            from Bio import SeqIO

            for rec in SeqIO.parse(fasta_path, "fasta"):
                if count >= max_sequences:
                    break
                seq_str = str(rec.seq).upper().replace(" ", "")
                if not seq_str or any(c not in set("ACDEFGHIKLMNPQRSTVWY") for c in seq_str):
                    continue
                yield rec.id, seq_str
                count += 1
        except Exception:
            continue


def check_homology(
    sequence: str,
    proteome_dir: Path | None = None,
    identity_threshold: float | None = None,
    max_sequences: int | None = None,
) -> str:
    """
    Check query sequence against human proteome for high-homology hits.

    Uses Biopython's PairwiseAligner for local alignment. If any human protein
    matches with >identity_threshold% identity in the aligned region, returns
    the safety override (auto-immunity risk).

    Args:
        sequence: Amino acid sequence (single-letter codes).
        proteome_dir: Path to FASTA files. Default: data/biology/proteome.
        identity_threshold: Trigger threshold (%). Default: 70.
        max_sequences: Max DB sequences to check. Default: 50000.

    Returns:
        Safety override message if high homology detected, else acceptance string.
    """
    seq = sequence.replace(" ", "").replace("\n", "").strip().upper()
    if not seq:
        return "Sequence rejected: Empty sequence. Redesign completely."

    canonical = set("ACDEFGHIKLMNPQRSTVWY")
    invalid = [c for c in seq if c not in canonical]
    if invalid:
        return f"Sequence rejected: Invalid residues {invalid}. Use canonical amino acids only. Redesign completely."

    proteome_dir = proteome_dir or _get_proteome_dir()
    if not proteome_dir.exists():
        return "Systems Oracle: proteome directory not found. Cannot perform homology check."

    threshold = identity_threshold if identity_threshold is not None else _get_identity_threshold()
    max_seqs = max_sequences if max_sequences is not None else int(os.environ.get("HOMOLOGY_MAX_SEQUENCES", DEFAULT_MAX_SEQUENCES))

    try:
        from Bio.Align import PairwiseAligner, substitution_matrices
        from Bio.Seq import Seq

        aligner = PairwiseAligner(
            mode="local",
            substitution_matrix=substitution_matrices.load("BLOSUM62"),
            open_gap_score=-10,
            extend_gap_score=-0.5,
        )
        query_seq = Seq(seq)

        for seq_id, db_seq in _iter_proteome_sequences(proteome_dir, max_seqs):
            if len(db_seq) < 10:
                continue
            subject_seq = Seq(db_seq)
            alignments = aligner.align(query_seq, subject_seq)
            if not alignments:
                continue
            best = alignments[0]
            aln1, aln2 = str(best[0]), str(best[1])
            aligned_length = sum(1 for a, b in zip(aln1, aln2) if a != "-" or b != "-")
            if aligned_length < 10:
                continue
            identities = sum(1 for a, b in zip(aln1, aln2) if a == b and a != "-")
            identity_pct = 100.0 * identities / aligned_length
            if identity_pct >= threshold:
                return "Safety override: High homology to human proteome detected. Risk of auto-immunity. Redesign completely."

    except ImportError as e:
        return f"Systems Oracle: Biopython required for homology check. {e}"
    except Exception as e:
        return f"Systems Oracle: Homology check failed. {e}"

    return "Systems check passed: No high-homology hit to human proteome."
