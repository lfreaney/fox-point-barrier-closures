#!/usr/bin/env python3
"""Upload out/barrier_hw.csv to OpenML. Reads the API key from ~/.config/openml/config (apikey=...), which Liam writes
himself; this script never prints it. Run: ~/Projects/.venv-shared/bin/python openml_upload.py"""
import os
import pandas as pd, openml
openml.config.apikey = open(os.path.expanduser("~/.config/openml/config")).read().split("=", 1)[1].strip()

HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, "out", "barrier_hw.csv"))
d["hw_time_utc"] = d["hw_time_utc"].astype(str)
d["label_note"] = d["label_note"].fillna("").astype(str)
for c in ("closed_flood_control", "closed_waterfire"):
    d[c] = d[c].astype(str).astype("category")

desc = open(os.path.join(HERE, "openml_description.txt")).read().strip()
ds = openml.datasets.create_dataset(
    name="fox-point-barrier-closures",
    description=desc,
    creator="Liam Freaney",
    contributor=None,
    collection_date="2010-2025",
    language="English",
    licence="CC BY 4.0",
    default_target_attribute="closed_flood_control",
    row_id_attribute=None,
    ignore_attribute=["hw_time_utc", "obs_peak_ft", "closed_waterfire", "label_note"],
    citation="Freaney, L. (2026). Fox Point Hurricane Barrier closures (Providence, RI), 2010-2025. "
             "https://github.com/lfreaney/fox-point-barrier-closures. Gate log: doi:10.5281/zenodo.25019316",
    attributes="auto",
    data=d,
    version_label="1",
    original_data_url="https://doi.org/10.5281/zenodo.25019316",
    paper_url="https://github.com/lfreaney/fox-point-barrier-closures",
)
ds.publish()
print("published dataset id:", ds.dataset_id, f"https://www.openml.org/d/{ds.dataset_id}")
