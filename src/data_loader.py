"""
data_loader.py
---------------
Downloads (with local caching) the three Our World in Data datasets used in
this dashboard:
- Incidence of malaria (WHO Global Health Observatory, via World Bank)
- Annual temperature anomalies (Copernicus/ERA5)
- Region mapping (OWID's continents classification)

Same caching and dynamic-column-detection pattern used across this
portfolio's other dashboards.
"""

from pathlib import Path
import pandas as pd
import requests

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Our World In Data data fetch/1.0"}

DATASETS = {
    "malaria_incidence": {
        "url": (
            "https://ourworldindata.org/grapher/"
            "incidence-of-malaria.csv"
            "?v=1&csvType=full&useColumnShortNames=false"
        ),
        "value_col": "malaria_incidence",
        "filename": "malaria_incidence.csv",
    },
    "temperature_anomaly": {
        "url": (
            "https://ourworldindata.org/grapher/"
            "annual-temperature-anomalies.csv"
            "?v=1&csvType=full&useColumnShortNames=false"
        ),
        "value_col": "temperature_anomaly",
        "filename": "temperature_anomaly.csv",
    },
    "region": {
        "url": (
            "https://ourworldindata.org/grapher/"
            "continents-according-to-our-world-in-data.csv"
            "?v=1&csvType=full&useColumnShortNames=false"
        ),
        "value_col": "region",
        "filename": "region.csv",
    },
}

ID_COLS = {"Entity", "Code", "Year"}
REGION_COL_RAW = "World region according to OWID"


def _download_csv(url: str, dest_path: Path) -> None:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    dest_path.write_bytes(response.content)


def _standardize_columns(df: pd.DataFrame, value_col_name: str) -> pd.DataFrame:
    """
    Renames the value column to a short name. Drops the region column if
    present, unless this IS the region dataset (its value_col_name is
    'region'), matching the fix applied in the EV transition dashboard
    after finding GDP per capita ships an extra region column.
    """
    df = df.copy()
    if value_col_name != "region":
        df = df.drop(columns=[REGION_COL_RAW], errors="ignore")

    value_cols = [c for c in df.columns if c not in ID_COLS]
    if len(value_cols) != 1:
        raise ValueError(
            f"Expected exactly 1 value column, found {len(value_cols)}: "
            f"{value_cols}. Inspect the CSV manually."
        )
    return df.rename(columns={value_cols[0]: value_col_name})


def load_dataset(key: str, force_refresh: bool = False) -> pd.DataFrame:
    """
    Loads a dataset by key ('malaria_incidence', 'temperature_anomaly',
    'region'), downloading it if not cached or if force_refresh=True.
    """
    if key not in DATASETS:
        raise KeyError(f"Unknown dataset: {key}. Options: {list(DATASETS)}")

    config = DATASETS[key]
    dest_path = RAW_DIR / config["filename"]

    if force_refresh or not dest_path.exists():
        _download_csv(config["url"], dest_path)

    df = pd.read_csv(dest_path)
    df = _standardize_columns(df, config["value_col"])
    return df


def load_all_raw(force_refresh: bool = False) -> dict[str, pd.DataFrame]:
    return {key: load_dataset(key, force_refresh) for key in DATASETS}
