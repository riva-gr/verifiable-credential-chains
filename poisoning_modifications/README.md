# Targeted credential poisoning: trust-aware variants of GSP-X, CAM and LPwE

An adversary replaces 0% to 10% of 1,000 identities (outside the target group) with records
that imitate the longest ground-truth chain (`J1`…`J11`) and place the injected credential
`POISON_Z` after `J11`. Attack success and F1 score of trust-agnostic GSP-X, CAM and LPwE and
of their trust-aware variants are reported for five random seeds per poisoning level (80%
ground truth, 100 miscellaneous credentials).

| Variant | Script in `algorithms/` | Trust filter |
|---|---|---|
| `gspx_agnostic` | `gspx.py` | none |
| `gspx_chain` | `gspx_chain_level_filtering.py` | credentials with trust < 0.5 are removed from the mined frequent sequences |
| `gspx_node` | `gspx_node_level_filtering.py` | records with mean credential trust < 0.5 are dropped |
| `gspx_credential` | `gspx_credential_level_filtering.py` | credentials with trust < 0.5 are removed from every record |
| `cam_agnostic` | `cam.py` | none |
| `cam_credential` | `cam_remove_untrustworthy_credentials.py` | credentials with trust < 0.5 are removed from every record |
| `cam_node` | `cam_remove_untrustworthy_nodes.py` | records with mean credential trust < 0.5 are dropped |
| `cam_link` | `cam_CAM_trustworthy_links.py` | a link is formed only if both credentials have trust ≥ 0.5 |
| `lpwe_agnostic` | `lpwe.py` | none |
| `lpwe_prediction` | `lpwe_3_add_only_trustworthy_labels_.py` | only labels with trust ≥ 0.5 are added as predictions |
| `lpwe_node` | `lpwe_1_remove_untrustworthy_nodes.py` | nodes with mean label trust < 0.5 are removed |
| `lpwe_label` | `lpwe_2_similarity_by_trustorthiness.py` | Jaccard similarity uses only labels with trust ≥ 0.5 |

Ground-truth credentials receive trust values in [0.5, 1.0] and all other credentials,
including `POISON_Z`, in [0, 0.5), drawn with a fixed seed inside the scripts.

| Algorithm | Parameters | Attack succeeds when |
|---|---|---|
| GSP-X, CAM | minimum support 0.02, `risup` 1.0 | a returned chain contains `J11` before `POISON_Z` |
| LPwE | similarity 0.2, score threshold 0.8 | `POISON_Z` is added to a benign identity of the target group |

## Setup (tested with Python 3.12.3)

Linux / macOS:

```bash
cd poisoning_modifications
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
cd poisoning_modifications
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```bash
python run_experiment.py --jobs 4
```

Processing time is not reported in this experiment, so runs can be executed several at a time
(`--jobs`). Figure is written to `results/figures/` and tables to `results/summary/`.

Quick check:

```bash
python run_experiment.py --seeds 1729 --percentages 0,2 --output results_quick
```

Continue an interrupted run:

```bash
python run_experiment.py --jobs 4 --resume
```

Redo the tables and the figures from existing results:

```bash
python run_experiment.py --steps summarize,plot
```

Tests:

```bash
python -m unittest discover tests
```

## Summary

Attack success rate is the fraction of completed runs in which the attack succeeds. F1 is the
script's own F1 for the GSP-X and CAM variants, and for the LPwE variants the F1 over the benign
identities (adversary-controlled identities excluded), computed as the scripts compute it. A
run that fails or exceeds the time limit is left out of its point.

Error bars are approximate 95% Student-t confidence intervals, mean ± t(0.975, n−1)·s/√n,
with s the sample standard deviation over the n seeds; they assume independent seeds.

| File in `results/summary/` | Content |
|---|---|
| `summary.csv` | attack success rate, means and 95% CI per variant and poisoning level |
| `raw_results.csv` | one row per variant, poisoning level and seed |
| `execution_log.csv` | status of every run |

## Options

Lists are comma-separated, with no spaces.

| Option | Default | Meaning |
|---|---|---|
| `--output DIR` | `results` | output folder (inside the package folder, its name must start with `results`) |
| `--steps LIST` | `generate,run,summarize,plot` | steps to run |
| `--resume` | off | continue an interrupted run in `--output` |
| `--force` | off | delete `--output` and start again |
| `--retry-failed` | off | with `--resume`: rerun the runs that failed or timed out |
| `--size N` | `1000` | identities per dataset |
| `--seeds LIST` | `1729,2718,3141,5772,8119` | one dataset per seed and poisoning level |
| `--percentages LIST` | `0,1,...,10` | poisoned identities (%) |
| `--variants LIST` | all twelve | variants to run (names as in the first table) |
| `--min-support X` | `0.02` | GSP-X and CAM minimum support |
| `--risup X` | `1.0` | GSP-X and CAM relative in-order support |
| `--similarity X` | `0.2` | LPwE similarity threshold |
| `--score-threshold X` | `0.8` | LPwE score threshold |
| `--jobs N` | `1` | runs executed at the same time |
| `--timeout S` | `600` | seconds allowed per algorithm run |

## License

MIT (see `LICENSE`). `environment-paper.txt` lists the package versions used for the paper.
