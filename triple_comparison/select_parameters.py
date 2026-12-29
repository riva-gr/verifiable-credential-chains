from __future__ import annotations

import csv
import json
import math
import statistics
import sys

import algorithm_runs
import config
import execute
import prepare_dataset

METRICS = ["time", "coverage", "accuracy", "precision", "recall", "f1"]
PARAMS = {"cam": ("min_support", "risup"), "gspx": ("min_support", "risup"),
          "lpwe": ("similarity", "score_threshold")}
PARAM_COLUMNS = ["min_support", "risup", "similarity", "score_threshold"]

T975 = [12.706205, 4.302653, 3.182446, 2.776445, 2.570582, 2.446912, 2.364624,
        2.306004, 2.262157, 2.228139, 2.200985, 2.178813, 2.160369, 2.144787,
        2.131450, 2.119905, 2.109816, 2.100922, 2.093024, 2.085963, 2.079614,
        2.073873, 2.068658, 2.063899, 2.059539, 2.055529, 2.051831, 2.048407,
        2.045230, 2.042272]
MAX_REPLICATES = len(T975) + 1
UNMATCHED = "ground-truth chains matched by no found chain:"


def series():
    return [(a, s) for a in config.ALGORITHMS
            for s in (algorithm_runs.SCORINGS if a != "lpwe" else ("wallet",))]


def load_runs():

    runs, problems = [], []
    for job in execute.job_list():
        key = execute.job_key(job)
        path = config.JOB_DIR / f"{key}.json"
        if not path.exists():
            problems.append(f"{key}: not run")
            continue
        rec = json.loads(path.read_text())
        if rec["status"].startswith("skipped"):
            problems.append(f"{key}: skipped")
            continue
        algo, p, e, pr = job["algo"], job["p"], job["e"], job["params"]
        if algo == "lpwe":
            settings = [("wallet", {"similarity": pr["similarity"], "score_threshold": t},
                         algorithm_runs.lpwe_relpath(pr["similarity"], t))
                        for t in config.SCORE_THRESHOLDS]
        else:
            settings = [(s, {"min_support": pr["min_support"], "risup": pr["risup"]},
                         algorithm_runs.chain_relpath(algo, pr["min_support"], pr["risup"], s))
                        for s in algorithm_runs.SCORINGS]
        for scoring, params, rel in settings:
            run = {"algorithm": algo, "scoring": scoring, "percentage": p, "replicate": e,
                   **params, "status": rec["status"]}
            if rec["status"] == "ok":
                if rel not in rec["rows"]:
                    problems.append(f"{key}: no result for {params}")
                    continue
                values = rec["rows"][rel].split()
                if int(values[0]) != p:
                    problems.append(f"{key}: result row of percentage {values[0]}")
                    continue
                run.update(zip(METRICS, map(float, values[1:7])))
            runs.append(run)
    return runs, problems


def select(runs):

    groups = {}
    for r in runs:
        groups.setdefault((r["algorithm"], r["scoring"], r["percentage"], r["replicate"]),
                          []).append(r)
    selected, empty = [], []
    for (algo, scoring, p, e), group in groups.items():
        ok = [r for r in group if r["status"] == "ok"]
        if not ok:
            empty.append(f"{algo} ({scoring}) {p}% replicate {e}")
            continue
        names = PARAMS[algo]
        best = max(ok, key=lambda r: (r["f1"], r[names[0]], r[names[1]]))
        tied = sum(r["f1"] == best["f1"] for r in ok)
        selected.append({**best, "tied_settings": tied,
                         "failed_settings": len(group) - len(ok)})
    if empty:
        sys.exit("no completed run to select from for: " + "; ".join(empty))
    order = {k: i for i, k in enumerate(series())}
    selected.sort(key=lambda r: (order[(r["algorithm"], r["scoring"])], r["percentage"],
                                 r["replicate"]))
    return selected


def found_chains(selected):

    texts = []
    for r in selected:
        if r["algorithm"] == "lpwe":
            continue
        job = {"algo": r["algorithm"], "p": r["percentage"], "e": r["replicate"],
               "params": {"min_support": r["min_support"], "risup": r["risup"]}}
        path = config.RUN_DIR / "chains" / f"{execute.job_key(job)}.txt"
        if not path.exists():
            continue
        text = path.read_text()
        for line in text.splitlines():
            if line.startswith(UNMATCHED):
                r["unmatched_gt_chains"] = int(line[len(UNMATCHED):])
        texts.append(f"=== {r['algorithm']} ({r['scoring']} scoring), {r['percentage']}%, "
                     f"replicate {r['replicate']}\n{text}")
    return texts


def interval(values):

    n = len(values)
    mean = statistics.mean(values)
    if n < 2:
        return mean, None, None, None
    sd = statistics.stdev(values)
    half = T975[n - 2] * sd / math.sqrt(n)
    return mean, sd, mean - half, mean + half


def summarize(selected):
    rows = []
    for algo, scoring in series():
        for p in config.PERCENTAGES:
            group = [r for r in selected if r["algorithm"] == algo
                     and r["scoring"] == scoring and r["percentage"] == p]
            if not group:
                continue
            row = {"algorithm": algo, "scoring": scoring, "percentage": p, "n": len(group)}
            for m in METRICS:
                mean, sd, low, high = interval([r[m] for r in group])
                row.update({f"{m}_mean": mean, f"{m}_sd": sd,
                            f"{m}_ci95_low": low, f"{m}_ci95_high": high})
            rows.append(row)
    return rows


def write_csv(path, rows, fields):
    def fmt(k, v):
        if v is None or k in PARAM_COLUMNS or not isinstance(v, float):
            return "" if v is None else v
        return f"{v:.10g}"
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(k, r.get(k)) for k in fields})


def main() -> None:
    prepare_dataset.verify_inputs()
    runs, problems = load_runs()
    if problems:
        print("\n".join(problems[:20]) + ("\n..." if len(problems) > 20 else ""))
        skipped = sum(x.endswith(": skipped") for x in problems)
        sys.exit(f"{len(problems)} runs of the grid are incomplete ({skipped} skipped by an "
                 "earlier version): complete them with run_experiment.py --resume"
                 + (" --retry-skipped" if skipped else ""))
    if not runs:
        sys.exit("no runs found: run the run step first")
    selected = select(runs)
    summary = summarize(selected)
    chains = found_chains(selected)

    out = config.RUN_DIR / "summary"
    out.mkdir(parents=True, exist_ok=True)
    ids = ["algorithm", "scoring", "percentage", "replicate"]
    write_csv(out / "selected_parameters.csv", selected,
              ids + PARAM_COLUMNS + METRICS + ["tied_settings", "failed_settings",
                                               "unmatched_gt_chains"])
    write_csv(out / "optimal_summary.csv", summary,
              ["algorithm", "scoring", "percentage", "n"] +
              [f"{m}_{s}" for m in METRICS for s in ("mean", "sd", "ci95_low", "ci95_high")])
    (out / "selected_chains.txt").write_text("\n".join(chains))
    write_csv(out / "all_runs.csv", runs, ids + PARAM_COLUMNS + ["status"] + METRICS)
    failed = [r for r in runs if r["status"] != "ok"]
    write_csv(out / "failed_runs.csv", failed, ids + PARAM_COLUMNS + ["status"])
    (out / "selection_settings.json").write_text(json.dumps({
        "algorithms": config.ALGORITHMS, "percentages": config.PERCENTAGES,
        "replicates": len(config.EXPERIMENTS),
        "min_supports": config.MIN_SUPPORTS, "risups": config.RISUPS,
        "similarities": config.SIMILARITIES, "score_thresholds": config.SCORE_THRESHOLDS,
        "selection": "highest F1 per algorithm, scoring, percentage and replicate, "
                     "using that replicate's ground truth",
        "scoring": {"chain": "CAM and GSP-X: each returned chain against the ground-truth "
                             "chain sharing the most credentials, averaged over the "
                             "returned chains",
                    "wallet": "each wallet against the ground-truth chain sharing the most "
                              "credentials with its visible ones; CAM and GSP-X on the hidden "
                              "credentials preceding the last visible one, LPwE on all "
                              "hidden credentials"},
        "f1_comparison": "exact, as printed by the algorithms (4 decimals)",
        "tie_rule": "largest min_support, then largest risup (CAM, GSP-X); "
                    "largest similarity, then largest score_threshold (LPwE)",
        "failed_runs": "excluded from the selection of their own replicate only",
        "error_bars": "approximate 95% Student-t CI: mean +/- t(0.975, n-1) * s / sqrt(n), "
                      "s = sample standard deviation (ddof=1)",
        "run_settings": "settings.json",
    }, indent=2))

    for r in summary:
        print(f"  {r['algorithm']:5s} {r['scoring']:6s} {r['percentage']:3d}%  F1 {r['f1_mean']:.3f}  "
              f"accuracy {r['accuracy_mean']:.3f}  time {r['time_mean']:.2f} s")
    failed_jobs = {(r["algorithm"], r["percentage"], r["replicate"], r.get("min_support"),
                    r.get("risup"), r.get("similarity")) for r in failed}
    print(f"{len(failed_jobs)} failed runs; tables written to {out}")


if __name__ == "__main__":
    main()
