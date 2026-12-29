import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["font.family"] = "sans-serif"
matplotlib.rcParams["font.sans-serif"] = ["Arial", "Liberation Sans", "DejaVu Sans"]

EFFECTIVENESS = [("gspx", "chain", "GSP-X (chain)", "-", "C0"),
                 ("cam", "chain", "CAM (chain)", "--", "C1"),
                 ("gspx", "wallet", "GSP-X (wallet)", "-.", "C3"),
                 ("cam", "wallet", "CAM (wallet)", "-.", "C4"),
                 ("lpwe", "wallet", "LPwE", ":", "C2")]
TIME = [("gspx", "chain", "GSP-X", "-", "C0"),
        ("cam", "chain", "CAM", "--", "C1"),
        ("lpwe", "wallet", "LPwE", ":", "C2")]
FIGURES = [("accuracy", "Accuracy", "accuracy.pdf", EFFECTIVENESS),
           ("f1", "F1 Score", "f1_score.pdf", EFFECTIVENESS),
           ("time", "Processing Time", "processing_time.pdf", TIME)]
FONT_SIZE = 42


def load():

    path = config.RUN_DIR / "summary" / "optimal_summary.csv"
    if not path.exists():
        sys.exit("summary/optimal_summary.csv missing: run the select step first")
    data = {}
    with open(path) as fh:
        for row in csv.DictReader(fh):
            data.setdefault((row["algorithm"], row["scoring"]), {})[
                int(row["percentage"])] = row
    return data


def bars(row, metric):

    mean = float(row[f"{metric}_mean"])
    if not row[f"{metric}_ci95_low"]:
        return mean, 0.0, 0.0
    low, high = float(row[f"{metric}_ci95_low"]), float(row[f"{metric}_ci95_high"])
    low = max(low, 0.0)
    if metric != "time":
        high = min(high, 1.0)
    return mean, mean - low, high - mean


def plot(data, metric, name, filename, curves):
    plt.figure(figsize=(8, 6))
    top, xs_all, shown = 0.0, [], 0
    for algo, scoring, label, style, color in curves:
        if (algo, scoring) not in data:
            continue
        series = data[(algo, scoring)]
        xs = sorted(series)
        xs_all += xs
        shown += 1
        mean, lower, upper = zip(*(bars(series[p], metric) for p in xs))
        top = max(top, 1.2 * max(mean), 1.05 * max(m + u for m, u in zip(mean, upper)))
        plt.errorbar(xs, mean, yerr=[lower, upper], label=label, fmt=style, color=color,
                     elinewidth=2, capsize=3, linewidth=2.5)

    xs = sorted(set(xs_all))
    plt.xlabel("Ground Truth (%)", fontsize=FONT_SIZE - 1)
    plt.ylabel("Time (s)" if metric == "time" else name, fontsize=FONT_SIZE)
    plt.title(name + " Comparison", fontsize=FONT_SIZE)
    if shown <= 3:
        plt.legend(fontsize=28, loc="best")
    else:
        plt.legend(fontsize=22, loc="best", handlelength=1.5, labelspacing=0.3,
                   borderpad=0.3)
    plt.xticks(xs, fontsize=28)
    plt.yticks(fontsize=28)
    plt.grid(True, which="both", linestyle="--", linewidth=0.5)
    if metric == "time":
        plt.xlim([min(xs) * 0.9, max(xs) * 1.01])
        plt.ylim([0, top])
    else:
        plt.xlim([min(xs), max(xs)])
        plt.ylim([0, 1.05])
    out = config.RUN_DIR / "figures" / filename
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=600, bbox_inches="tight")
    plt.close()
    print(out)


def main() -> None:
    data = load()
    for metric, name, filename, curves in FIGURES:
        plot(data, metric, name, filename, curves)


if __name__ == "__main__":
    main()
