import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALGORITHM_DIR = ROOT / "algorithms"
GENERATOR_FILE = ROOT / "generator" / "create_poisoning_datasets.py"


VARIANTS = {
    "gspx_chain": ("gspx", "gspx_chain_level_filtering.py", "GT_and_CSV_files_noise20",
                   "Chain-level filtering", "-", "C0", "o"),
    "gspx_node": ("gspx", "gspx_node_level_filtering.py", "GT_and_CSV_files_noise20",
                  "Node-level filtering", "--", "C1", "s"),
    "gspx_credential": ("gspx", "gspx_credential_level_filtering.py",
                        "GT_and_CSV_files_noise20", "Credential-level filtering", ":", "C2",
                        "^"),
    "gspx_agnostic": ("gspx", "gspx.py", "GT_and_CSV_files", "Trust agnostic", "-.", "C3",
                      "D"),
    "cam_credential": ("cam", "cam_remove_untrustworthy_credentials.py",
                       "GT_and_CSV_files_noise20", "Credential-level filtering", "-", "C0",
                       "o"),
    "cam_node": ("cam", "cam_remove_untrustworthy_nodes.py", "GT_and_CSV_files_noise20",
                 "Node-level filtering", "--", "C1", "s"),
    "cam_link": ("cam", "cam_CAM_trustworthy_links.py", "GT_and_CSV_files_noise20",
                 "Link-level filtering", ":", "C2", "^"),
    "cam_agnostic": ("cam", "cam.py", "GT_and_CSV_files", "Trust agnostic", "-.", "C3", "D"),
    "lpwe_prediction": ("lpwe", "lpwe_3_add_only_trustworthy_labels_.py",
                        "GT_and_CSV_files_noise20", "Prediction-level filtering", "-", "C0",
                        "o"),
    "lpwe_node": ("lpwe", "lpwe_1_remove_untrustworthy_nodes.py", "GT_and_CSV_files_noise20",
                  "Node-level filtering", "--", "C1", "s"),
    "lpwe_label": ("lpwe", "lpwe_2_similarity_by_trustorthiness.py",
                   "GT_and_CSV_files_noise20", "Label-level filtering", ":", "C2", "^"),
    "lpwe_agnostic": ("lpwe", "lpwe.py", "GT_and_CSV_files", "Trust agnostic", "-.", "C3",
                      "D"),
}

DEFAULTS = {

    "output": str(ROOT / "results"),

    "size": 1000,
    "seeds": [1729, 2718, 3141, 5772, 8119],
    "percentages": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "poison_label": "POISON_Z",

    "variants": list(VARIANTS),
    "min_support": 0.02,
    "risup": 1.0,
    "similarity": 0.2,
    "score_threshold": 0.8,

    "jobs": 1,
    "timeout": 600,
}

SETTINGS = dict(DEFAULTS)
SETTINGS.update(json.loads(os.environ.get("POISONING_SETTINGS", "{}")))

OUT_DIR = Path(SETTINGS["output"]).resolve()
RUN_DIR = OUT_DIR
DATA_DIR = OUT_DIR / "datasets"
WORK_DIR = OUT_DIR / "_work"
JOB_DIR = OUT_DIR / "_job_outputs"

SIZE = SETTINGS["size"]
SEEDS = list(SETTINGS["seeds"])
PERCENTAGES = list(SETTINGS["percentages"])
POISON_LABEL = SETTINGS["poison_label"]
RUN_VARIANTS = list(SETTINGS["variants"])
MIN_SUPPORT, RISUP = SETTINGS["min_support"], SETTINGS["risup"]
SIMILARITY, SCORE_THRESHOLD = SETTINGS["similarity"], SETTINGS["score_threshold"]
JOBS = SETTINGS["jobs"]
TIMEOUT_S = SETTINGS["timeout"]

LABELS = {"gspx": "GSP-X", "cam": "CAM", "lpwe": "LPwE"}
GT_PERCENTAGE = 80
DATA_DIRNAME = "GT_and_CSV_files"


def data_dir(percentage) -> Path:
    return DATA_DIR / f"poison_{int(percentage)}pct" / DATA_DIRNAME
