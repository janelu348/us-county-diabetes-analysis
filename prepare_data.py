from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import requests


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"

PLACES_URL = (
    "https://data.cdc.gov/api/views/d3i6-k6z5/"
    "rows.csv?accessType=DOWNLOAD"
)
SVI_URL = (
    "https://svi.cdc.gov/Documents/Data/2022/csv/"
    "states_counties/SVI_2022_US_county.csv"
)
PM25_URL = "https://data.cdc.gov/resource/53mz-4zqd.csv"
COUNTY_GEOJSON_URL = (
    "https://raw.githubusercontent.com/plotly/datasets/master/"
    "geojson-counties-fips.json"
)


def download_file(url: str, destination: Path) -> None:
    """Download a file only when it is not already available."""
    if destination.exists():
        print(f"Using cached file: {destination.name}")
        return

    print(f"Downloading: {destination.name}")
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    destination.write_bytes(response.content)


def format_fips(series: pd.Series, width: int) -> pd.Series:
    """Convert numeric FIPS values to strings and keep leading zeros."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.isna().any():
        raise ValueError("A FIPS column contains missing or invalid values.")
    return numeric.astype("int64").astype(str).str.zfill(width)


def load_pm25_data(cache_path: Path) -> pd.DataFrame:
    """Download county-level annual PM2.5 averages calculated by the CDC API."""
    if cache_path.exists():
        print(f"Using cached file: {cache_path.name}")
        return pd.read_csv(cache_path)

    print("Downloading and aggregating PM2.5 data for 2022...")
    parameters = {
        "$select": (
            "statefips,countyfips,"
            "avg(pm25_mean_pred) as PM25_Annual_Mean,"
            "count(distinct date) as Days_Available"
        ),
        "$where": "year = '2022'",
        "$group": "statefips,countyfips",
        "$limit": 50000,
    }
    response = requests.get(PM25_URL, params=parameters, timeout=180)
    response.raise_for_status()
    pm25 = pd.read_csv(io.StringIO(response.text))
    pm25.to_csv(cache_path, index=False)
    return pm25


def prepare_data() -> pd.DataFrame:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    places_path = RAW_DIR / "PLACES_County_2024.csv"
    svi_path = RAW_DIR / "SVI_2022_US_COUNTY.csv"
    pm25_path = RAW_DIR / "pm25_county_2022.csv"

    download_file(PLACES_URL, places_path)
    download_file(SVI_URL, svi_path)
    download_file(COUNTY_GEOJSON_URL, DATA_DIR / "us_counties.geojson")

    places = pd.read_csv(places_path, low_memory=False)
    svi = pd.read_csv(svi_path, low_memory=False)
    pm25 = load_pm25_data(pm25_path)

    places_columns = [
        "StateAbbr",
        "StateDesc",
        "CountyName",
        "CountyFIPS",
        "TotalPopulation",
        "CASTHMA_AdjPrev",
        "COPD_AdjPrev",
        "DIABETES_AdjPrev",
        "OBESITY_AdjPrev",
    ]
    svi_columns = [
        "FIPS",
        "RPL_THEME1",
        "RPL_THEME2",
        "RPL_THEME3",
        "RPL_THEME4",
        "RPL_THEMES",
    ]

    places_selected = places[places_columns].copy()
    svi_selected = svi[svi_columns].copy()

    places_selected["CountyFIPS"] = format_fips(
        places_selected["CountyFIPS"],
        width=5,
    )
    svi_selected["FIPS"] = format_fips(svi_selected["FIPS"], width=5)

    pm25_columns = {
        column.lower(): column
        for column in pm25.columns
    }
    pm25 = pm25.rename(
        columns={
            pm25_columns["pm25_annual_mean"]: "PM25_Annual_Mean",
            pm25_columns["days_available"]: "Days_Available",
        }
    )
    numeric_pm25_columns = [
        "statefips",
        "countyfips",
        "PM25_Annual_Mean",
        "Days_Available",
    ]
    for column in numeric_pm25_columns:
        pm25[column] = pd.to_numeric(pm25[column], errors="coerce")
    pm25 = pm25.dropna(subset=numeric_pm25_columns).copy()
    pm25["FIPS"] = (
        format_fips(pm25["statefips"], width=2)
        + format_fips(pm25["countyfips"], width=3)
    )

    health_svi = places_selected.merge(
        svi_selected,
        left_on="CountyFIPS",
        right_on="FIPS",
        how="inner",
        validate="one_to_one",
    ).drop(columns="FIPS")

    final_data = health_svi.merge(
        pm25[["FIPS", "PM25_Annual_Mean"]],
        left_on="CountyFIPS",
        right_on="FIPS",
        how="inner",
        validate="one_to_one",
    ).drop(columns="FIPS")

    analysis_columns = [
        "CASTHMA_AdjPrev",
        "COPD_AdjPrev",
        "DIABETES_AdjPrev",
        "OBESITY_AdjPrev",
        "RPL_THEME1",
        "RPL_THEME2",
        "RPL_THEME3",
        "RPL_THEME4",
        "RPL_THEMES",
        "PM25_Annual_Mean",
    ]
    final_data[analysis_columns] = final_data[analysis_columns].apply(
        pd.to_numeric,
        errors="coerce",
    )
    final_data = (
        final_data.dropna(subset=analysis_columns)
        .sort_values(["StateDesc", "CountyName"])
        .reset_index(drop=True)
    )

    if final_data["CountyFIPS"].duplicated().any():
        raise ValueError("Duplicate County FIPS codes were found.")

    output_path = DATA_DIR / "diabetes_county_analysis_data.csv"
    final_data.to_csv(output_path, index=False)

    print(f"Prepared {len(final_data):,} county rows.")
    print(f"Saved data to: {output_path}")
    return final_data


if __name__ == "__main__":
    prepare_data()
