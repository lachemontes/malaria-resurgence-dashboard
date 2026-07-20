"""
metrics.py
----------
Two distinct pieces of analysis, kept in separate functions because they
answer different questions and carry different levels of evidentiary
weight:

1. compute_resurgence(): finds each country's historic low point in
   malaria incidence and compares it to the most recent value. This is a
   within-country, descriptive measure. It does not compare countries to
   each other or to a model, it just asks "how far has this country
   moved from its own best point."

2. compute_temperature_correlation(): an EXPLORATORY correlation between
   a country's temperature anomaly and malaria incidence over time. This
   is deliberately NOT framed as prediction or causation. Malaria trends
   are driven primarily by control program funding, insecticide and drug
   resistance, and population movement into risk areas. Temperature and
   malaria incidence can share a rising or falling trend over the same
   years for reasons that have nothing to do with each other, so a
   correlation here is a starting point for a question, not an answer.
"""

import numpy as np
import pandas as pd
from scipy import stats


def compute_resurgence(
    df: pd.DataFrame,
    value_col: str = "malaria_incidence",
    min_year_for_recent: int | None = None,
) -> pd.DataFrame:
    """
    For each country, finds the year and value of its lowest recorded
    malaria incidence, and compares it to the most recent available
    value (or the value in min_year_for_recent, if given).

    Returns one row per country with columns:
        Entity, Code, region, comparison_region,
        historic_low_year, historic_low_value,
        recent_year, recent_value,
        resurgence_ratio, resurgence_flag

    resurgence_ratio = recent_value / historic_low_value (using +0.01 in
    both numerator and denominator to avoid division by zero for
    countries that reached exactly 0 at their historic low, a common
    outcome for countries that came close to eliminating malaria).

    resurgence_flag is True when resurgence_ratio > 2, meaning recent
    incidence is at least double the historic low. This threshold is a
    judgment call, not a statistically derived cutoff, and is documented
    as such in the dashboard.
    """
    working = df.dropna(subset=[value_col]).copy()
    rows = []

    for (entity, code), group in working.groupby(["Entity", "Code"]):
        group_sorted = group.sort_values("Year")
        historic_low_row = group_sorted.loc[group_sorted[value_col].idxmin()]

        if min_year_for_recent is not None:
            recent_candidates = group_sorted[group_sorted["Year"] <= min_year_for_recent]
            if recent_candidates.empty:
                continue
            recent_row = recent_candidates.iloc[-1]
        else:
            recent_row = group_sorted.iloc[-1]

        historic_low_value = historic_low_row[value_col]
        recent_value = recent_row[value_col]
        resurgence_ratio = (recent_value + 0.01) / (historic_low_value + 0.01)

        rows.append({
            "Entity": entity,
            "Code": code,
            "region": group_sorted["region"].iloc[0],
            "comparison_region": group_sorted["comparison_region"].iloc[0],
            "historic_low_year": int(historic_low_row["Year"]),
            "historic_low_value": historic_low_value,
            "recent_year": int(recent_row["Year"]),
            "recent_value": recent_value,
            "resurgence_ratio": resurgence_ratio,
            "resurgence_flag": resurgence_ratio > 2,
        })

    return pd.DataFrame(rows)


def compute_temperature_correlation(
    df: pd.DataFrame,
    value_col: str = "malaria_incidence",
    temperature_col: str = "temperature_anomaly",
    min_overlapping_years: int = 10,
) -> pd.DataFrame:
    """
    For each country, computes the Pearson correlation between its
    malaria incidence and temperature anomaly time series.

    Only countries with at least min_overlapping_years of overlapping,
    non-null data in both columns are included, since a correlation
    computed on very few points is not meaningful.

    Returns one row per country with columns:
        Entity, Code, region, comparison_region,
        n_years, correlation, p_value
    """
    working = df.dropna(subset=[value_col, temperature_col]).copy()
    rows = []

    for (entity, code), group in working.groupby(["Entity", "Code"]):
        if len(group) < min_overlapping_years:
            continue

        correlation, p_value = stats.pearsonr(group[value_col], group[temperature_col])

        rows.append({
            "Entity": entity,
            "Code": code,
            "region": group["region"].iloc[0],
            "comparison_region": group["comparison_region"].iloc[0],
            "n_years": len(group),
            "correlation": correlation,
            "p_value": p_value,
        })

    return pd.DataFrame(rows)
