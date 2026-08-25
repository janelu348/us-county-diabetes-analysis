from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_PATH = DATA_DIR / "diabetes_county_analysis_data.csv"
GEOJSON_PATH = DATA_DIR / "us_counties.geojson"

SOFT_PINK = "#e88daa"
DARK_PINK = "#9f3f61"
SOFT_PINK_SCALE = [
    [0.00, "#fff7fa"],
    [0.25, "#fbdce6"],
    [0.50, "#f4b8ca"],
    [0.75, "#df7e9f"],
    [1.00, "#a94469"],
]

METRICS = {
    "Diabetes prevalence": {
        "column": "DIABETES_AdjPrev",
        "label": "Diabetes prevalence (%)",
        "format": ".1f",
    },
    "Obesity prevalence": {
        "column": "OBESITY_AdjPrev",
        "label": "Obesity prevalence (%)",
        "format": ".1f",
    },
    "Social Vulnerability Index": {
        "column": "RPL_THEMES",
        "label": "Social Vulnerability Index",
        "format": ".3f",
    },
    "Annual PM2.5": {
        "column": "PM25_Annual_Mean",
        "label": "Annual mean PM2.5 (µg/m³)",
        "format": ".2f",
    },
}

PREDICTORS = {
    "Social Vulnerability Index": {
        "column": "RPL_THEMES",
        "label": "Social Vulnerability Index",
    },
    "Obesity prevalence": {
        "column": "OBESITY_AdjPrev",
        "label": "Obesity prevalence (%)",
    },
    "Annual PM2.5": {
        "column": "PM25_Annual_Mean",
        "label": "Annual mean PM2.5 (µg/m³)",
    },
}


st.set_page_config(
    page_title="U.S. County Diabetes Explorer",
    page_icon="🌸",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #fffafc;
    }
    div[data-testid="stMetric"] {
        background: #fff0f5;
        border: 1px solid #f3c6d5;
        border-radius: 14px;
        padding: 14px 16px;
    }
    div[data-testid="stMetricLabel"] {
        color: #79334e;
    }
    section[data-testid="stSidebar"] {
        background-color: #fff2f6;
        border-right: 1px solid #f3c6d5;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #fff0f5;
        border-radius: 10px 10px 0 0;
        padding: 8px 16px;
    }
    .stTabs [aria-selected="true"] {
        color: #8f3457;
        font-weight: 700;
    }
    h1, h2, h3 {
        color: #713047;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
    data = pd.read_csv(DATA_PATH, dtype={"CountyFIPS": "string"})
    data["CountyFIPS"] = data["CountyFIPS"].str.zfill(5)
    return data


@st.cache_data
def load_geojson() -> dict:
    with GEOJSON_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def pink_bar_chart(
    data: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    x_label: str,
    text_format: str = ".1f",
) -> go.Figure:
    chart_data = data.sort_values(x)
    text_values = chart_data[x].map(lambda value: format(value, text_format))
    figure = go.Figure(
        go.Bar(
            x=chart_data[x],
            y=chart_data[y],
            orientation="h",
            marker_color=SOFT_PINK,
            text=text_values,
            textposition="outside",
            hovertemplate="%{y}<br>%{x:.2f}<extra></extra>",
        )
    )
    figure.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=None,
        template="plotly_white",
        paper_bgcolor="#fffafc",
        plot_bgcolor="#fffafc",
        margin=dict(l=10, r=45, t=60, b=20),
        height=430,
    )
    return figure


data = load_data()
county_geojson = load_geojson()

st.title("U.S. County Diabetes Explorer")
st.write(
    "Explore diabetes prevalence and its relationship with obesity, social "
    "vulnerability, and air pollution across U.S. counties."
)

st.sidebar.header("Filters")
selected_metric_name = st.sidebar.selectbox(
    "Map measure",
    list(METRICS),
)
selected_metric = METRICS[selected_metric_name]

state_options = ["All states"] + sorted(data["StateDesc"].dropna().unique().tolist())
selected_state = st.sidebar.selectbox("State", state_options)

if selected_state == "All states":
    selected_county = "All counties"
    st.sidebar.caption("Select a state to filter by county.")
else:
    county_options = ["All counties"] + sorted(
        data.loc[data["StateDesc"].eq(selected_state), "CountyName"]
        .dropna()
        .unique()
        .tolist()
    )
    selected_county = st.sidebar.selectbox("County", county_options)

filtered_data = data.copy()
if selected_state != "All states":
    filtered_data = filtered_data.loc[filtered_data["StateDesc"].eq(selected_state)]
if selected_county != "All counties":
    filtered_data = filtered_data.loc[filtered_data["CountyName"].eq(selected_county)]

st.sidebar.markdown("---")
st.sidebar.info(
    "The dashboard shows county-level estimates. The results describe "
    "relationships, but they do not prove cause and effect."
)

metric_column = selected_metric["column"]
metric_label = selected_metric["label"]
metric_format = selected_metric["format"]

card1, card2, card3, card4 = st.columns(4)
card1.metric("Counties shown", f"{len(filtered_data):,}")
card2.metric(
    "Average diabetes",
    f"{filtered_data['DIABETES_AdjPrev'].mean():.1f}%",
)
card3.metric(
    "Average obesity",
    f"{filtered_data['OBESITY_AdjPrev'].mean():.1f}%",
)
metric_suffix = "%" if metric_column in {"DIABETES_AdjPrev", "OBESITY_AdjPrev"} else ""
card4.metric(
    f"Average {selected_metric_name.lower()}",
    f"{format(filtered_data[metric_column].mean(), metric_format)}{metric_suffix}",
)

overview_tab, relationships_tab, model_tab, data_tab = st.tabs(
    ["Overview", "Relationships", "Model results", "Data"]
)

with overview_tab:
    st.subheader(f"County map: {selected_metric_name}")
    map_figure = px.choropleth(
        filtered_data,
        geojson=county_geojson,
        locations="CountyFIPS",
        featureidkey="id",
        color=metric_column,
        color_continuous_scale=SOFT_PINK_SCALE,
        hover_name="CountyName",
        hover_data={
            "StateDesc": True,
            "CountyFIPS": False,
            "DIABETES_AdjPrev": ":.1f",
            "OBESITY_AdjPrev": ":.1f",
            "RPL_THEMES": ":.3f",
            "PM25_Annual_Mean": ":.2f",
        },
        labels={
            "StateDesc": "State",
            "DIABETES_AdjPrev": "Diabetes (%)",
            "OBESITY_AdjPrev": "Obesity (%)",
            "RPL_THEMES": "SVI",
            "PM25_Annual_Mean": "PM2.5",
            metric_column: metric_label,
        },
        scope="usa",
    )
    if selected_state != "All states":
        map_figure.update_geos(fitbounds="locations", visible=False)
    else:
        map_figure.update_geos(scope="usa", visible=False)
    map_figure.update_layout(
        coloraxis_colorbar_title=metric_label,
        paper_bgcolor="#fffafc",
        margin=dict(l=0, r=0, t=10, b=0),
        height=560,
    )
    st.plotly_chart(map_figure, width="stretch")

    if len(filtered_data) == 1:
        county_row = filtered_data.iloc[0]
        st.subheader(f"{county_row['CountyName']} County, {county_row['StateDesc']}")
        detail1, detail2, detail3, detail4 = st.columns(4)
        detail1.metric("Diabetes", f"{county_row['DIABETES_AdjPrev']:.1f}%")
        detail2.metric("Obesity", f"{county_row['OBESITY_AdjPrev']:.1f}%")
        detail3.metric("SVI", f"{county_row['RPL_THEMES']:.3f}")
        detail4.metric("PM2.5", f"{county_row['PM25_Annual_Mean']:.2f} µg/m³")
    else:
        top_counties = filtered_data.nlargest(10, metric_column).copy()
        top_counties["County label"] = (
            top_counties["CountyName"] + ", " + top_counties["StateAbbr"]
        )
        area_name = selected_state if selected_state != "All states" else "the United States"
        top_figure = pink_bar_chart(
            top_counties,
            x=metric_column,
            y="County label",
            title=f"Highest {selected_metric_name} in {area_name}",
            x_label=metric_label,
            text_format=metric_format,
        )
        st.plotly_chart(top_figure, width="stretch")
        st.caption(
            "This chart shows the ten counties with the highest estimated "
            f"{selected_metric_name.lower()} in the current selection."
        )

with relationships_tab:
    st.subheader("Diabetes and County Conditions")
    predictor_name = st.selectbox(
        "Choose a predictor",
        list(PREDICTORS),
        key="predictor_select",
    )
    predictor = PREDICTORS[predictor_name]
    predictor_column = predictor["column"]

    if len(filtered_data) >= 3:
        relationship_figure = px.scatter(
            filtered_data,
            x=predictor_column,
            y="DIABETES_AdjPrev",
            trendline="ols",
            hover_name="CountyName",
            hover_data={"StateDesc": True, "CountyFIPS": False},
            labels={
                predictor_column: predictor["label"],
                "DIABETES_AdjPrev": "Diabetes prevalence (%)",
                "StateDesc": "State",
            },
            title=f"Diabetes and {predictor_name}",
        )
        relationship_figure.update_traces(
            marker=dict(color=SOFT_PINK, size=8, opacity=0.70),
            selector=dict(mode="markers"),
        )
        relationship_figure.update_traces(
            line=dict(color=DARK_PINK, width=3),
            selector=dict(mode="lines"),
        )
        relationship_figure.update_layout(
            template="plotly_white",
            paper_bgcolor="#fffafc",
            plot_bgcolor="#fffafc",
            height=560,
        )
        st.plotly_chart(relationship_figure, width="stretch")

        correlation = filtered_data[[predictor_column, "DIABETES_AdjPrev"]].corr().iloc[0, 1]
        if correlation >= 0.70:
            strength = "strong positive"
        elif correlation >= 0.40:
            strength = "moderate positive"
        elif correlation > 0:
            strength = "weak positive"
        elif correlation <= -0.70:
            strength = "strong negative"
        elif correlation <= -0.40:
            strength = "moderate negative"
        else:
            strength = "weak negative"
        st.info(
            f"The correlation is {correlation:.2f}. This shows a {strength} "
            f"relationship between {predictor_name.lower()} and diabetes prevalence "
            "in the current selection. This relationship does not prove causation."
        )
    else:
        st.info("Choose all counties in a state, or all states, to view this relationship.")

with model_tab:
    st.subheader("Model Performance")
    st.write(
        "Three regression models were compared with 5-fold cross-validation. "
        "Gradient Boosting had the best average results."
    )

    final1, final2, final3 = st.columns(3)
    final1.metric("Final test R²", "0.795")
    final2.metric("Final test MAE", "0.817")
    final3.metric("Final test RMSE", "1.040")

    st.caption(
        "MAE and RMSE are measured in percentage points. Lower values are better. "
        "For R², higher values are better."
    )

    model_results = pd.DataFrame(
        {
            "Model": ["Linear Regression", "Random Forest", "Gradient Boosting"],
            "R²": [0.740, 0.751, 0.770],
            "MAE": [0.896, 0.870, 0.842],
            "RMSE": [1.164, 1.137, 1.094],
        }
    )
    metric_choice = st.radio(
        "Cross-validation measure",
        ["R²", "MAE", "RMSE"],
        horizontal=True,
    )
    results_figure = px.bar(
        model_results.sort_values(metric_choice),
        x=metric_choice,
        y="Model",
        orientation="h",
        text=metric_choice,
        color_discrete_sequence=[SOFT_PINK],
        title=f"Model Comparison Using {metric_choice}",
    )
    results_figure.update_traces(texttemplate="%{text:.3f}", textposition="outside")
    results_figure.update_layout(
        template="plotly_white",
        paper_bgcolor="#fffafc",
        plot_bgcolor="#fffafc",
        height=390,
        showlegend=False,
        margin=dict(l=10, r=45, t=60, b=20),
    )
    st.plotly_chart(results_figure, width="stretch")

    feature_importance = pd.DataFrame(
        {
            "Feature": [
                "Annual PM2.5",
                "Obesity prevalence",
                "Social Vulnerability Index",
            ],
            "Importance": [0.057, 0.366, 0.578],
        }
    )
    importance_figure = pink_bar_chart(
        feature_importance,
        x="Importance",
        y="Feature",
        title="Gradient Boosting Feature Importance",
        x_label="Feature importance",
        text_format=".3f",
    )
    st.plotly_chart(importance_figure, width="stretch")
    st.info(
        "Social vulnerability was the most important feature in this model, "
        "followed by obesity prevalence. Feature importance does not show causation."
    )

with data_tab:
    st.subheader("County Data")
    display_columns = [
        "StateDesc",
        "CountyName",
        "CountyFIPS",
        "TotalPopulation",
        "DIABETES_AdjPrev",
        "OBESITY_AdjPrev",
        "RPL_THEMES",
        "PM25_Annual_Mean",
    ]
    display_names = {
        "StateDesc": "State",
        "CountyName": "County",
        "CountyFIPS": "County FIPS",
        "TotalPopulation": "Population",
        "DIABETES_AdjPrev": "Diabetes (%)",
        "OBESITY_AdjPrev": "Obesity (%)",
        "RPL_THEMES": "SVI",
        "PM25_Annual_Mean": "PM2.5",
    }
    table_data = filtered_data[display_columns].rename(columns=display_names)
    st.dataframe(table_data, width="stretch", hide_index=True)
    st.download_button(
        "Download filtered data",
        data=table_data.to_csv(index=False).encode("utf-8"),
        file_name="filtered_diabetes_county_data.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption(
    "Sources: CDC PLACES 2024 release, CDC/ATSDR Social Vulnerability Index 2022, "
    "and CDC Environmental Public Health Tracking PM2.5 data for 2022."
)
