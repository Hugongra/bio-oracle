#!/usr/bin/env python3
"""RLPF agent loop: iterate sequence through Oracles until accepted or max attempts."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure skills package is importable
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Load .env for GROQ_API_KEY
_dotenv_path = REPO_ROOT / ".cursor" / ".env"
if _dotenv_path.exists():
    from dotenv import load_dotenv
    load_dotenv(_dotenv_path)

DEFAULT_MAX_ATTEMPTS = 10


def _get_llm():
    """Return LLM for sequence generation, or None if unavailable."""
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not groq_key or groq_key == "gsk_your-key-here":
        return None
    try:
        from langchain_groq import ChatGroq
        return ChatGroq(api_key=groq_key, temperature=0.7, model="llama-3.3-70b-versatile")
    except ImportError:
        return None


def _generate_new_sequence(llm, current_sequence: str, errors: list[str]) -> str:
    """Use LLM to generate a new sequence addressing the Oracle errors."""
    error_text = "\n".join(f"- {e}" for e in errors)
    prompt = f"""You are a computational biologist designing a protein sequence for therapeutic use.

The following sequence was REJECTED by validation Oracles:

Current sequence: {current_sequence}

Oracle errors:
{error_text}

Generate a NEW protein sequence (single-letter amino acid codes only: ACDEFGHIKLMNPQRSTVWY) that addresses these errors.
- If PLL/evolution rejected: make the sequence more natural (conservative substitutions, avoid rare motifs).
- If homology/systems rejected: reduce similarity to human proteins (mutate away from human-like regions).

Output ONLY the new sequence, nothing else. No explanation, no header, no spaces. Just the amino acid string."""
    response = llm.invoke(prompt)
    return str(response.content).strip().upper().replace(" ", "").replace("\n", "")


def _mutate_fallback(sequence: str, errors: list[str]) -> str:
    """Simple mutation fallback when LLM unavailable: swap a few residues."""
    import random
    canonical = list("ACDEFGHIKLMNPQRSTVWY")
    seq_list = list(sequence)
    if len(seq_list) < 3:
        return sequence + random.choice(canonical)
    n_mutate = min(3, max(1, len(seq_list) // 10))
    indices = random.sample(range(len(seq_list)), n_mutate)
    for i in indices:
        seq_list[i] = random.choice([c for c in canonical if c != seq_list[i]])
    return "".join(seq_list)


def main() -> None:
    parser = argparse.ArgumentParser(description="RLPF agent loop: Oracle validation with LLM retry.")
    parser.add_argument("--input", required=True, help="Path to initial sequence file")
    parser.add_argument("--output", required=True, help="Path to write final accepted sequence")
    parser.add_argument("--update-observed", default="", help="Path to observed_values.json to add final_sequence")
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    if not input_path.exists():
        raise SystemExit(f"Initial sequence file not found: {input_path}")

    sequence = input_path.read_text(encoding="utf-8").strip().replace(" ", "").replace("\n", "").upper()
    if not sequence:
        raise SystemExit("Initial sequence is empty.")

    # Import Oracles (same logic as MCP tools)
    try:
        from skills.oracle_evolution import evaluate_pll
    except ImportError:
        raise SystemExit("Evolution Oracle not available. Install transformers and torch.")

    try:
        from skills.oracle_systems import check_homology
    except ImportError:
        raise SystemExit("Systems Oracle not available. Install biopython.")

    llm = _get_llm()
    if llm is None:
        print("Warning: GROQ_API_KEY not set. Using random mutation fallback for retries.", file=sys.stderr)

    for attempt in range(1, args.max_attempts + 1):
        errors: list[str] = []

        # Oracle 1: evaluate_evolution
        evolution_result = evaluate_pll(sequence)
        if isinstance(evolution_result, str):
            errors.append(evolution_result)
        # else: float PLL score, accepted

        # Oracle 2: evaluate_systems (only if evolution passed)
        if not errors:
            systems_result = check_homology(sequence)
            if "Safety override" in systems_result or "Redesign completely" in systems_result:
                errors.append(systems_result)

        if not errors:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(sequence, encoding="utf-8")
            if args.update_observed:
                import json
                obs_path = Path(args.update_observed)
                if obs_path.exists():
                    data = json.loads(obs_path.read_text(encoding="utf-8"))
                else:
                    data = {"values": {}}
                data["final_sequence"] = sequence
                obs_path.parent.mkdir(parents=True, exist_ok=True)
                obs_path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
            print(f"[agent_loop] Accepted after {attempt} attempt(s). Final sequence length: {len(sequence)}")
            return

        print(f"[agent_loop] Attempt {attempt}/{args.max_attempts} rejected: {errors[0][:80]}...", file=sys.stderr)
        if llm:
            sequence = _generate_new_sequence(llm, sequence, errors)
        else:
            sequence = _mutate_fallback(sequence, errors)

        # Validate LLM output
        canonical = set("ACDEFGHIKLMNPQRSTVWY")
        sequence = "".join(c for c in sequence if c in canonical)
        if len(sequence) < 5:
            sequence = sequence + "MKTAV"[: 5 - len(sequence)]

    raise SystemExit(f"RLPF agent loop failed after {args.max_attempts} attempts. No sequence passed all Oracles.")


if __name__ == "__main__":
    main()
