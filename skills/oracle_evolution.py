#!/usr/bin/env python3
"""Evolution Oracle: ESM2-based pseudo-log-likelihood (PLL) evaluation of protein sequences."""

from __future__ import annotations

import os
from typing import Union

import torch

# Configurable threshold: sequences with PLL below this are rejected
# Override via PLL_THRESHOLD env var (e.g. PLL_THRESHOLD=-100)
DEFAULT_PLL_THRESHOLD = -100.0


def _get_threshold() -> float:
    raw = os.environ.get("PLL_THRESHOLD", "")
    if raw:
        try:
            return float(raw)
        except ValueError:
            pass
    return DEFAULT_PLL_THRESHOLD


def _load_model():
    """Lazy-load ESM2 model and tokenizer (cached at module level)."""
    if _load_model._model is None:
        from transformers import AutoModelForMaskedLM, AutoTokenizer

        model_name = "facebook/esm2_t33_650M_UR50D"
        _load_model._tokenizer = AutoTokenizer.from_pretrained(model_name)
        _load_model._model = AutoModelForMaskedLM.from_pretrained(model_name)
        _load_model._model.eval()
    return _load_model._model, _load_model._tokenizer


_load_model._model = None
_load_model._tokenizer = None


def evaluate_pll(sequence: str, threshold: float | None = None) -> Union[float, str]:
    """
    Evaluate pseudo-log-likelihood (PLL) of a protein sequence using ESM2.

    Masks each amino acid in turn, computes the log probability of the true
    residue given context, and returns the sum (PLL). Higher (less negative)
    scores indicate more 'natural' sequences.

    Args:
        sequence: Amino acid sequence (single-letter codes, e.g. "MKTAV...").
        threshold: Rejection threshold. If None, uses PLL_THRESHOLD env or default.

    Returns:
        float: PLL score if above threshold.
        str: Structured error message if below threshold.
    """
    seq = sequence.replace(" ", "").replace("\n", "").strip().upper()
    if not seq:
        return "Sequence rejected: Empty sequence. Mutate sequence and retry."

    # Validate canonical amino acids (single-letter codes)
    canonical = set("ACDEFGHIKLMNPQRSTVWY")
    invalid = [c for c in seq if c not in canonical]
    if invalid:
        return f"Sequence rejected: Invalid residues {invalid}. Use canonical amino acids only. Mutate sequence and retry."

    # ESM2 max length 1022
    if len(seq) > 1022:
        return f"Sequence rejected: Length {len(seq)} exceeds ESM2 max (1022). Mutate sequence and retry."

    thresh = threshold if threshold is not None else _get_threshold()

    try:
        model, tokenizer = _load_model()
    except Exception as e:
        return f"Sequence rejected: Model load error: {e}. Mutate sequence and retry."

    with torch.no_grad():
        inputs = tokenizer(seq, return_tensors="pt")
        input_ids = inputs["input_ids"]
        attention_mask = inputs.get("attention_mask")

        if attention_mask is None:
            attention_mask = torch.ones_like(input_ids)

        # Positions to score: skip special tokens (typically [CLS]=0, [SEP]=last)
        seq_len = input_ids.shape[1]
        pll = 0.0
        n_scored = 0

        for i in range(1, seq_len - 1):
            # Skip padding
            if attention_mask[0, i].item() == 0:
                continue

            masked = input_ids.clone()
            masked[0, i] = tokenizer.mask_token_id

            outputs = model(masked, attention_mask=attention_mask)
            logits = outputs.logits[0, i]
            log_probs = torch.log_softmax(logits, dim=-1)
            true_id = input_ids[0, i].item()
            pll += log_probs[true_id].item()
            n_scored += 1

        if n_scored == 0:
            return "Sequence rejected: No valid positions to score. Mutate sequence and retry."

        pll_score = pll  # total PLL (sum over residues)

    if pll_score < thresh:
        return f"Sequence rejected: PLL score {pll_score:.4f} is below threshold. Mutate sequence and retry."

    return pll_score
