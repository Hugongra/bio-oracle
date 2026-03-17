#!/usr/bin/env python3
"""Generate animated GIF for README showing BioOracle pipeline flow."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
except ImportError:
    print("matplotlib required: pip install matplotlib", file=sys.stderr)
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    Image = None  # PillowWriter uses it internally

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "biooracle-flow.gif"
STAGES = [
    "execution",
    "rlpf_agent_loop",
    "deterministic_validation",
    "human_reports",
    "paper_drafts",
    "cursor_rules",
    "corrections",
    "integration_summary",
]
ORACLES = ["evaluate_evolution", "evaluate_systems"]


def draw_frame(ax, highlight_idx: int):
    """Draw one frame of the animation."""
    ax.clear()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis("off")
    ax.set_facecolor("#0d1117")

    # Title
    ax.text(5, 11.2, "BioOracle Pipeline", fontsize=14, ha="center", color="#58a6ff", weight="bold")
    ax.text(5, 10.6, "RLPF: Evolution + Systems Oracles", fontsize=9, ha="center", color="#8b949e")

    # Pipeline stages (horizontal)
    n = len(STAGES)
    for i, stage in enumerate(STAGES):
        x = 0.5 + (9.0 * i) / max(1, n - 1)
        color = "#238636" if i == highlight_idx else "#21262d"
        edge = "#58a6ff" if i == highlight_idx else "#30363d"
        box = FancyBboxPatch((x - 0.45, 8.2), 0.9, 0.5, boxstyle="round,pad=0.02",
                             facecolor=color, edgecolor=edge, linewidth=2)
        ax.add_patch(box)
        label = "rlpf" if stage == "rlpf_agent_loop" else stage[:8]
        ax.text(x, 8.45, label, fontsize=6, ha="center", va="center", color="white")

    # RLPF loop detail (when highlighting rlpf)
    if highlight_idx == 1:
        # Oracles box
        oracle_box = FancyBboxPatch((2, 4), 6, 3.5, boxstyle="round,pad=0.05",
                                    facecolor="#161b22", edgecolor="#58a6ff", linewidth=1.5)
        ax.add_patch(oracle_box)
        ax.text(5, 7.2, "RLPF Agent Loop", fontsize=10, ha="center", color="#58a6ff", weight="bold")
        ax.text(5, 6.5, "initial_seq → evaluate_evolution → evaluate_systems", fontsize=7, ha="center", color="#8b949e")
        ax.text(5, 5.8, "reject → LLM mutation → retry (max 10)", fontsize=7, ha="center", color="#8b949e")
        ax.text(5, 5.1, "pass → final_sequence.txt", fontsize=7, ha="center", color="#238636")
    else:
        # Minimal oracle hint
        ax.text(5, 6, "Oracles: evolution (ESM2 PLL) + systems (homology)", fontsize=8, ha="center", color="#8b949e")

    # Footer
    ax.text(5, 0.8, "github.com/Hugongra/bio-oracle", fontsize=7, ha="center", color="#484f58")


def main():
    Path(OUTPUT).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 6), facecolor="#0d1117")
    fig.patch.set_facecolor("#0d1117")

    def update(frame):
        draw_frame(ax, frame % len(STAGES))

    anim = FuncAnimation(fig, update, frames=len(STAGES) * 2, interval=800, repeat=True)
    writer = PillowWriter(fps=1.5)
    anim.save(OUTPUT, writer=writer, dpi=100)
    plt.close()
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
