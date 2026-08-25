# U.S. County Diabetes Analysis

## Project Overview

This project studies diabetes prevalence across U.S. counties. It combines
county health estimates, social vulnerability data, and annual PM2.5 air
pollution estimates.

The analysis explores the relationships between diabetes, social
vulnerability, obesity, and PM2.5. It also compares machine learning models
that predict county-level diabetes prevalence.

## Research Question

How are social vulnerability and PM2.5 associated with diabetes prevalence
across U.S. counties, and how well can these factors predict county-level
diabetes prevalence?

Obesity prevalence was added as a predictor after the first model analysis.

## Data

The prepared dataset contains 3,051 counties and 15 columns. County FIPS codes
connect the three source datasets.

Main variables:

- `DIABETES_AdjPrev`: age-adjusted diabetes prevalence (%)
- `OBESITY_AdjPrev`: age-adjusted obesity prevalence (%)
- `RPL_THEMES`: overall Social Vulnerability Index percentile rank
- `PM25_Annual_Mean`: annual mean PM2.5 concentration (µg/m³)

Data sources:

- [CDC PLACES, 2024 release](https://data.cdc.gov/d/d3i6-k6z5)
- [CDC/ATSDR Social Vulnerability Index, 2022](https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html)
- [CDC Daily County-Level PM2.5 Concentrations](https://data.cdc.gov/d/53mz-4zqd)
- [Plotly U.S. county GeoJSON](https://github.com/plotly/datasets/blob/master/geojson-counties-fips.json)

The selected PLACES health measures use 2022 BRFSS estimates. SVI and PM2.5
data are also from 2022.

## Methods

The project includes:

- data cleaning and county FIPS standardization
- exploratory data analysis and correlation charts
- linear regression diagnostics
- Random Forest and Gradient Boosting models
- 5-fold cross-validation
- final model evaluation on test data

## Key Results

- Gradient Boosting had the best average cross-validation results.
- Its average cross-validation R² was 0.770 and its MAE was 0.842 percentage
  points.
- The final Gradient Boosting test R² was 0.795.
- Social vulnerability was the most important feature in the final model,
  followed by obesity prevalence.

These are county-level associations and predictions. They do not prove that
any predictor causes diabetes.

## Interactive Dashboard

[Open the live U.S. County Diabetes Explorer](https://us-county-diabetes-analysis.streamlit.app/)

The Streamlit dashboard includes:

* a county map with state and county filters
* diabetes, obesity, SVI, and PM2.5 measures
* relationship charts with trend lines
* model results and feature importance
* a filtered data table and CSV download

## Project Structure

```text
us-county-diabetes-analysis/
├── .streamlit/
│   └── config.toml
├── app.py
├── PORTFOLIO_DESCRIPTION.md
├── prepare_data.py
├── README.md
├── requirements.txt
├── data/
│   ├── diabetes_county_analysis_data.csv
│   └── us_counties.geojson
└── notebooks/
    └── diabetes_county_analysis.ipynb
```

## Run the Dashboard

Clone the repository and open the project folder:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd us-county-diabetes-analysis
```

Install the packages:

```bash
pip install -r requirements.txt
```

Start Streamlit:

```bash
streamlit run app.py
```

## Rebuild the Prepared Data

The prepared CSV is included so the dashboard can start quickly. To download
the public source data and rebuild it, run:

```bash
python prepare_data.py
```

Downloaded raw files are saved inside `data/raw/`. This folder is not tracked
by Git because the files can be recreated.

## Author

Janeth Garcia Rodriguez
