"""
Unit tests for data_cleaning.py, metrics.py, and clustering.py.
Use synthetic data, no network calls.
"""

import numpy as np
import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_cleaning import clean_and_merge
from src.metrics import compute_resurgence, compute_temperature_correlation
from src.clustering import run_resurgence_clustering


def _make_raw_fixture():
    malaria = pd.DataFrame({
        "Entity": ["Alpha"] * 5 + ["World"] * 5,
        "Code": ["ALP"] * 5 + ["OWID_WRL"] * 5,
        "Year": list(range(2020, 2025)) * 2,
        "malaria_incidence": [20, 15, 10, 5, 12, 100, 90, 80, 70, 60],
    })
    temperature = pd.DataFrame({
        "Entity": ["Alpha"] * 5,
        "Code": ["ALP"] * 5,
        "Year": list(range(2020, 2025)),
        "temperature_anomaly": [0.5, 0.6, 0.7, 0.8, 0.9],
    })
    region = pd.DataFrame({
        "Entity": ["Alpha"],
        "Code": ["ALP"],
        "region": ["South America"],
    })
    return {"malaria_incidence": malaria, "temperature_anomaly": temperature, "region": region}


def test_clean_and_merge_filters_aggregates():
    raw = _make_raw_fixture()
    merged = clean_and_merge(raw, save=False)
    assert "World" not in merged["Entity"].values
    assert set(merged["Entity"].unique()) == {"Alpha"}


def test_compute_resurgence_detects_rebound():
    df = pd.DataFrame({
        "Entity": ["Rebounder"] * 6,
        "Code": ["REB"] * 6,
        "Year": [2018, 2019, 2020, 2021, 2022, 2023],
        "malaria_incidence": [20, 10, 5, 8, 15, 25],
        "region": ["South America"] * 6,
        "comparison_region": ["Latin America"] * 6,
    })
    resurgence = compute_resurgence(df)
    row = resurgence.iloc[0]
    assert row["historic_low_value"] == 5
    assert row["recent_value"] == 25
    assert row["resurgence_flag"] == True


def test_compute_temperature_correlation_requires_min_years():
    df = pd.DataFrame({
        "Entity": ["Short"] * 3,
        "Code": ["SHO"] * 3,
        "Year": [2020, 2021, 2022],
        "malaria_incidence": [10, 12, 14],
        "temperature_anomaly": [0.5, 0.6, 0.7],
        "region": ["South America"] * 3,
        "comparison_region": ["Latin America"] * 3,
    })
    result = compute_temperature_correlation(df, min_overlapping_years=10)
    assert result.empty


def test_run_resurgence_clustering_produces_valid_labels():
    np.random.seed(1)
    rows = []
    for i in range(15):
        for y in range(2000, 2020):
            val = 20 * np.exp(-0.1 * (y - 2000)) if i % 2 == 0 else 200 + np.random.normal(0, 10)
            rows.append({
                "Entity": f"C{i}", "Code": f"C{i}", "Year": y,
                "malaria_incidence": max(val, 0.01),
                "region": "Test", "comparison_region": "Latin America",
            })
    df = pd.DataFrame(rows)
    resurgence = compute_resurgence(df)
    clustered, meta = run_resurgence_clustering(resurgence)
    assert "cluster" in clustered.columns
    assert meta["k"] >= 2
