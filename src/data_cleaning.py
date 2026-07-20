"""
data_cleaning.py
-----------------
Cleaning and merging of malaria incidence, temperature anomaly, and
region.

Design decisions:

1. FILTERING AGGREGATES: same convention as the rest of this portfolio.
   Entities present in OWID's region mapping (with a non-null region) are
   real countries; everything else ("World", "Latin America and
   Caribbean (WB)", income-group aggregates) is excluded.

2. MERGE: starts from malaria incidence and LEFT JOINs temperature
   anomaly onto it. Temperature anomaly has near-universal country
   coverage, so this join rarely introduces gaps, but the left join
   keeps the convention consistent with the rest of the portfolio:
   missing values stay visible as NaN rather than silently dropping
   country-years.

3. COMPARISON REGION: adds a `comparison_region` column with three
   values: "Latin America", "Africa", or "Other". Africa maps directly
   from OWID's region field, which already isolates it cleanly. Latin
   America needs an explicit country list instead, because OWID's own
   region field groups Mexico, Central America, and the Caribbean under
   "North America" together with the US and Canada, a boundary that
   would misrepresent the Latin America comparison if used as-is.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.data_loader import load_all_raw

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

LATIN_AMERICA_COUNTRIES = {
    "Argentina", "Bolivia", "Brazil", "Chile", "Colombia", "Ecuador",
    "Guyana", "Paraguay", "Peru", "Suriname", "Uruguay", "Venezuela",
    "Mexico", "Belize", "Costa Rica", "El Salvador", "Guatemala",
    "Honduras", "Nicaragua", "Panama", "Cuba", "Dominican Republic",
    "Haiti",
}


def _assign_comparison_region(row) -> str:
    if row["Entity"] in LATIN_AMERICA_COUNTRIES:
        return "Latin America"
    if row["region"] == "Africa":
        return "Africa"
    return "Other"


def clean_and_merge(
    raw: dict[str, pd.DataFrame] | None = None, save: bool = True
) -> pd.DataFrame:
    """
    Combines malaria incidence, temperature anomaly, and region into a
    single long-format DataFrame.

    Returns columns:
        Entity, Code, Year, malaria_incidence, temperature_anomaly,
        region, comparison_region
    """
    if raw is None:
        raw = load_all_raw()

    malaria = raw["malaria_incidence"]
    temperature = raw["temperature_anomaly"][["Entity", "Code", "Year", "temperature_anomaly"]]
    region = raw["region"][["Entity", "Code", "region"]]

    valid_entities = set(region.loc[region["region"].notna(), "Code"])
    malaria = malaria[malaria["Code"].isin(valid_entities)].copy()
    n_before = malaria["Code"].nunique()

    merged = malaria.merge(temperature, on=["Entity", "Code", "Year"], how="left")
    merged = merged.merge(region, on=["Entity", "Code"], how="left")
    merged["comparison_region"] = merged.apply(_assign_comparison_region, axis=1)

    n_with_temp = merged.loc[merged["temperature_anomaly"].notna(), "Code"].nunique()
    n_latam = merged.loc[merged["comparison_region"] == "Latin America", "Code"].nunique()
    n_africa = merged.loc[merged["comparison_region"] == "Africa", "Code"].nunique()
    print(
        f"[data_cleaning] Countries with malaria incidence data: {n_before}. "
        f"Of those, with temperature anomaly available: {n_with_temp}, "
        f"in Latin America: {n_latam}, in Africa: {n_africa}."
    )

    result = merged.sort_values(["Entity", "Year"]).reset_index(drop=True)

    if save:
        dest = PROCESSED_DIR / "merged_dataset.csv"
        result.to_csv(dest, index=False)
        print(f"[data_cleaning] Cleaned dataset saved to {dest}")

    return result
