import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D

import config

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["font.family"] = "sans-serif"
matplotlib.rcParams["font.sans-serif"] = ["Arial", "Liberation Sans", "DejaVu Sans"]

FONT_SIZE = 42
TICK_FONT_SIZE = 28
FIGURE_SIZE = (15.4, 11)
COLORS = ["#ffffff", "#fcbba1", "#fc9272", "#fb6a4a", "#de2d26", "#a50f15"]


def groups(present):
    result = []
    for algo, name in config.LABELS.items():
        variants = [v for v, spec in config.VARIANTS.items() if spec[0] == algo and v in present]
        variants.sort(key=lambda v: not v.endswith("_agnostic"))
        if variants:
            result.append((name, [(v, config.VARIANTS[v][3].replace(" filtering", ""))
                                  for v in variants]))
    return result


def main():
    path = config.RUN_DIR / "summary" / "summary.csv"
    if not path.exists():
        raise SystemExit("summary/summary.csv missing: run the summarize step first")
    with path.open(newline="", encoding="utf-8") as input_file:
        rows = list(csv.DictReader(input_file))
    cell = {(r["variant"], int(r["poison_percentage"])): r for r in rows}
    levels = sorted({int(r["poison_percentage"]) for r in rows})
    blocks = groups({r["variant"] for r in rows})

    cmap = ListedColormap(COLORS)
    norm = BoundaryNorm([-10, 10, 30, 50, 70, 90, 110], cmap.N)
    fig = plt.figure(figsize=FIGURE_SIZE)
    grid = fig.add_gridspec(len(blocks), 2, width_ratios=[1, 0.035], hspace=0.07, wspace=0.03,
                            height_ratios=[len(items) for _, items in blocks])
    axes = [fig.add_subplot(grid[k, 0]) for k in range(len(blocks))]
    image = None
    for ax, (_, items) in zip(axes, blocks):
        rate = np.full((len(items), len(levels)), np.nan)
        for i, (variant, _) in enumerate(items):
            for j, p in enumerate(levels):
                r = cell.get((variant, p))
                if r is None or not int(r["completed_runs"]):
                    continue
                ok, hit = int(r["completed_runs"]), int(r["successful_runs"])
                rate[i, j] = 100.0 * hit / ok
                color = "white" if rate[i, j] >= 70 else ("#999999" if hit == 0 else "black")
                ax.text(j, i, f"{hit}/{ok}", ha="center", va="center",
                        fontsize=TICK_FONT_SIZE, color=color)
        image = ax.imshow(rate, cmap=cmap, norm=norm, aspect="auto")
        ax.set_xticks(range(len(levels)))
        ax.set_xticklabels([str(p) for p in levels], fontsize=TICK_FONT_SIZE)
        ax.set_yticks(range(len(items)))
        ax.set_yticklabels([label for _, label in items], fontsize=28) #///////////
        ax.set_xticks(np.arange(-0.5, len(levels), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(items), 1), minor=True)
        ax.grid(which="minor", color="#d9d9d9", linewidth=0.8)
        ax.tick_params(which="minor", length=0)
        for spine in ax.spines.values():
            spine.set_linewidth(2.5)
        if ax is not axes[-1]:
            ax.tick_params(axis="x", labelbottom=False)

    axes[0].set_title("Targeted Poisoning Attack Success", fontsize=FONT_SIZE, pad=12)
    axes[-1].set_xlabel("Poisoned Identities (%)", fontsize=FONT_SIZE)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    left = min(t.get_window_extent(renderer).x0 for ax in axes for t in ax.get_yticklabels())
    for ax, (name, _) in zip(axes, blocks):
        x = ax.transAxes.inverted().transform((left, 0))[0] - 0.015
        ax.add_line(Line2D([x, x], [0.03, 0.97], transform=ax.transAxes, color="black",
                           linewidth=3, clip_on=False))
        ax.text(x - 0.015, 0.5, name, transform=ax.transAxes, ha="right", va="center",
                fontsize=FONT_SIZE, fontweight="bold", rotation=90)

    bar = fig.colorbar(image, cax=fig.add_subplot(grid[:, 1]), ticks=[0, 20, 40, 60, 80, 100])
    bar.set_label("Attack Success (%)", fontsize=FONT_SIZE)
    bar.ax.tick_params(labelsize=TICK_FONT_SIZE)

    output_directory = config.RUN_DIR / "figures"
    output_directory.mkdir(parents=True, exist_ok=True)
    out = output_directory / "poisoning_attack_success_heatmap.pdf"
    fig.savefig(out, dpi=600, bbox_inches="tight")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
