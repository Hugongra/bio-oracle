#!/usr/bin/env python3
"""Write initial candidate sequence from config to artifacts for RLPF agent loop."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    config_path = Path(args.config) if args.config else repo_root / "configs" / "initial_sequence.yaml"
    if not config_path.exists():
        config_path = repo_root / "configs" / "initial_sequence.example.yaml"
    if not config_path.exists():
        raise SystemExit(f"Initial sequence config not found. Create configs/initial_sequence.yaml with initial_sequence: 'MKKTA...'")

    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}

    sequence = config.get("initial_sequence", "").strip()
    if not sequence:
        raise SystemExit("initial_sequence is empty in config.")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(sequence, encoding="utf-8")


if __name__ == "__main__":
    main()
