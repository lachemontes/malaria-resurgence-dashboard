"""
app.py
------
Interactive dashboard: malaria resurgence, comparing Latin America and
Africa.

Run with: streamlit run app.py
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_cleaning import clean_and_merge
from src.metrics import compute_resurgence, compute_temperature_correlation
from src.clustering import run_resurgence_clustering

st.set_page_config(
    page_title="Malaria Resurgence",
    layout="wide",
    initial_sidebar_state="expanded",
)

REGION_COLORS = {
    "Latin America": "#C1440E",
    "Africa": "#2E7D6B",
    "Other": "#B8AFA0",
}

DEFAULT_HIGHLIGHT = ["Colombia", "Venezuela", "Nigeria", "Kenya"]


@st.cache_data(ttl="24h", show_spinner="Downloading and cleaning OWID data...")
def get_data() -> pd.DataFrame:
    return clean_and_merge()


try:
    df = get_data()
except Exception as e:
    st.error(
        f"Could not load data from Our World in Data. "
        f"Check your internet connection. Error detail: {e}"
    )
    st.stop()

# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------

st.sidebar.title("Controls")

region_scope = st.sidebar.multiselect(
    "Regions to compare",
    options=["Latin America", "Africa", "Other"],
    default=["Latin America", "Africa"],
)

highlight_countries = st.sidebar.multiselect(
    "Countries to highlight",
    options=sorted(df["Entity"].unique()),
    default=[c for c in DEFAULT_HIGHLIGHT if c in df["Entity"].unique()],
)

scope_df = df[df["comparison_region"].isin(region_scope)].copy()

st.title("Malaria Resurgence")
st.caption(
    "Source: Our World in Data. Datasets used: Incidence of malaria "
    "(World Health Organization, via World Bank), Annual temperature "
    "anomalies (Copernicus Climate Change Service)."
)

if scope_df.empty:
    st.warning("No data for the current region selection. Choose at least one region.")
    st.stop()

n_countries = scope_df["Entity"].nunique()
st.info(f"Showing **{n_countries} countries** across {', '.join(region_scope)}.")

# --------------------------------------------------------------------------
# Section 1: Regional scale comparison
# --------------------------------------------------------------------------

st.header("1. The scale gap between regions")

latest_year = int(scope_df["Year"].max())
latest_df = scope_df[scope_df["Year"] == latest_year].dropna(subset=["malaria_incidence"])

region_summary = (
    latest_df.groupby("comparison_region")["malaria_incidence"]
    .agg(["median", "mean", "count"])
    .reset_index()
    .rename(columns={"comparison_region": "Region", "median": "Median incidence",
                      "mean": "Mean incidence", "count": "Countries with data"})
)

col1, col2 = st.columns([1, 2])
with col1:
    st.markdown(f"**Regional summary, {latest_year}:**")
    st.dataframe(region_summary.round(2), hide_index=True, use_container_width=True)

with col2:
    fig_box = px.box(
        latest_df,
        x="comparison_region",
        y="malaria_incidence",
        color="comparison_region",
        color_discrete_map=REGION_COLORS,
        points="all",
        hover_name="Entity",
        labels={"comparison_region": "Region", "malaria_incidence": "Incidence (per 1,000 at risk)"},
        title=f"Distribution of malaria incidence by region, {latest_year}",
    )
    fig_box.update_layout(height=420, showlegend=False)
    st.plotly_chart(fig_box, use_container_width=True)

st.markdown(
    "This sets the scale before looking at trends: Africa's burden is "
    "typically an order of magnitude higher than Latin America's, even "
    "in countries where Latin America is seeing a resurgence. The two "
    "regions are telling different stories, not the same story at "
    "different volumes."
)

# --------------------------------------------------------------------------
# Section 2: Trajectories over time
# --------------------------------------------------------------------------

st.header("2. Malaria incidence over time")

fig_trend = px.line(
    scope_df[scope_df["Entity"].isin(highlight_countries)] if highlight_countries else scope_df,
    x="Year",
    y="malaria_incidence",
    color="Entity",
    line_dash="comparison_region",
    labels={
        "malaria_incidence": "Incidence (per 1,000 population at risk)",
        "Year": "Year",
    },
    title="Malaria incidence over time, highlighted countries",
)
fig_trend.update_layout(height=500)
st.plotly_chart(fig_trend, use_container_width=True)

st.markdown(
    "Each line is a country's own history. A country that looks flat "
    "near zero for years and then rises is the resurgence pattern this "
    "dashboard is built to catch, regardless of which region it belongs "
    "to."
)

# --------------------------------------------------------------------------
# Section 3: Resurgence detection
# --------------------------------------------------------------------------

st.header("3. Which countries have lost ground since their historic low")

resurgence = compute_resurgence(scope_df)

fig_resurgence = px.scatter(
    resurgence,
    x="historic_low_value",
    y="resurgence_ratio",
    color="comparison_region",
    color_discrete_map=REGION_COLORS,
    symbol="resurgence_flag",
    hover_name="Entity",
    log_x=True,
    labels={
        "historic_low_value": "Historic low incidence (log scale)",
        "resurgence_ratio": "Recent value / historic low",
        "comparison_region": "Region",
        "resurgence_flag": "Resurgence (ratio > 2)",
    },
    title="Resurgence: how far each country has moved from its own best point",
)
fig_resurgence.add_hline(y=2, line_dash="dash", line_color="gray")
fig_resurgence.update_layout(height=520)
st.plotly_chart(fig_resurgence, use_container_width=True)

st.markdown(
    "The dashed line marks a resurgence ratio of 2, recent incidence at "
    "least double the country's own historic low. That threshold is a "
    "judgment call, not a statistically derived cutoff."
)

flagged = resurgence[resurgence["resurgence_flag"]].sort_values("resurgence_ratio", ascending=False)
if not flagged.empty:
    st.markdown("**Countries flagged for resurgence, by region:**")
    st.dataframe(
        flagged[["Entity", "comparison_region", "historic_low_year", "historic_low_value", "recent_year", "recent_value", "resurgence_ratio"]]
        .rename(columns={
            "Entity": "Country", "comparison_region": "Region", "historic_low_year": "Low year",
            "historic_low_value": "Low value", "recent_year": "Recent year",
            "recent_value": "Recent value", "resurgence_ratio": "Ratio",
        }).round(2),
        hide_index=True, use_container_width=True,
    )
else:
    st.markdown("No countries in the current scope cross the resurgence threshold.")

# --------------------------------------------------------------------------
# Section 4: Country pattern clusters
# --------------------------------------------------------------------------

st.header("4. Malaria control pattern clusters (K-means)")

with st.expander("How is this calculated?", expanded=False):
    st.markdown(
        """
Countries are grouped by two standardized features derived from Section 3:
how low incidence got at its best point, and how much it has rebounded
since (log(historic low) and resurgence ratio). The number of clusters (k)
is chosen automatically by maximizing the silhouette score between k=2
and k=6. Region is shown as color, but is not one of the clustering
features, so a cluster mixing Africa and Latin America means those
countries share a control pattern despite the scale difference shown in
Section 1.

Label limitation: labels compare each cluster's median against the global
median. With k > 2, two distinct clusters can share a label.
"""
    )

try:
    clustered, cluster_meta = run_resurgence_clustering(resurgence)
except ValueError as e:
    st.warning(f"Could not run clustering: {e}")
    clustered, cluster_meta = None, None

if clustered is not None:
    col1, col2 = st.columns([2, 1])

    with col1:
        fig_cluster = px.scatter(
            clustered.dropna(subset=["cluster_label"]),
            x="historic_low_value",
            y="resurgence_ratio",
            color="cluster_label",
            symbol="comparison_region",
            hover_name="Entity",
            log_x=True,
            labels={
                "historic_low_value": "Historic low incidence (log scale)",
                "resurgence_ratio": "Recent value / historic low",
                "cluster_label": "Pattern",
                "comparison_region": "Region",
            },
            title=f"Clusters (k={cluster_meta['k']}, chosen by silhouette score)",
        )
        fig_cluster.update_layout(height=480)
        st.plotly_chart(fig_cluster, use_container_width=True)

    with col2:
        st.markdown("**Silhouette score per k tested:**")
        sil_df = pd.DataFrame(
            {"k": list(cluster_meta["silhouette_scores"].keys()),
             "silhouette": list(cluster_meta["silhouette_scores"].values())}
        )
        st.dataframe(sil_df, hide_index=True, use_container_width=True)

    st.markdown("**Composition of each cluster:**")
    for cluster_id, label in cluster_meta["label_map"].items():
        cluster_rows = clustered[clustered["cluster"] == cluster_id]
        countries_in_cluster = cluster_rows["Entity"].tolist()
        region_counts = cluster_rows["comparison_region"].value_counts().to_dict()
        region_summary_str = ", ".join(f"{r}: {c}" for r, c in region_counts.items())
        preview = ", ".join(countries_in_cluster[:8])
        suffix = "..." if len(countries_in_cluster) > 8 else ""
        st.markdown(f"- **{label}** ({len(countries_in_cluster)} countries, {region_summary_str}): {preview}{suffix}")

# --------------------------------------------------------------------------
# Section 5: Exploratory temperature correlation
# --------------------------------------------------------------------------

st.header("5. Exploratory: does temperature anomaly move with malaria incidence")

st.warning(
    "This section is exploratory, not predictive and not causal. Malaria "
    "trends are driven mainly by control program funding, insecticide and "
    "drug resistance, and population movement into risk areas. Temperature "
    "and malaria incidence can rise or fall together over the same years "
    "for reasons unrelated to each other. A correlation here is a starting "
    "point for a question, not an answer."
)

correlation_df = compute_temperature_correlation(scope_df)

if correlation_df.empty:
    st.markdown("Not enough overlapping years of data to compute this for the current scope.")
else:
    fig_corr = px.bar(
        correlation_df.sort_values("correlation"),
        x="correlation",
        y="Entity",
        color="comparison_region",
        color_discrete_map=REGION_COLORS,
        labels={
            "correlation": "Correlation (temperature anomaly vs. malaria incidence)",
            "Entity": "Country",
            "comparison_region": "Region",
        },
        title="Country-level correlation, temperature anomaly vs. malaria incidence",
        height=max(400, len(correlation_df) * 18),
    )
    st.plotly_chart(fig_corr, use_container_width=True)
    st.markdown(
        "A positive bar means temperature anomaly and malaria incidence moved "
        "in the same direction over this country's data; negative means they "
        "moved in opposite directions. Neither implies the other caused it."
    )

# --------------------------------------------------------------------------
# Methodological note
# --------------------------------------------------------------------------

st.divider()
st.subheader("Methodological note")
st.markdown(
    """
- **Correlation does not imply causation**, and this applies with extra
  force to Section 5: temperature and malaria incidence both change over
  time for many reasons, and moving together does not mean one drives
  the other.
- **The resurgence ratio and cluster analysis are descriptive**, not
  predictive.
- **The resurgence threshold (ratio > 2) is a judgment call**, chosen to
  separate meaningful rebounds from ordinary year-to-year noise, not a
  statistically derived cutoff.
- **Region definitions**: Africa comes directly from OWID's region
  field. Latin America is defined by an explicit country list in this
  dashboard's code, because OWID groups Mexico, Central America, and the
  Caribbean under "North America" together with the US and Canada.
- **Scale matters**: Africa's malaria burden is typically an order of
  magnitude higher than Latin America's. A resurgence ratio treats a
  rebound from a low base the same as one from a high base, so compare
  the raw incidence values in Section 1 alongside the ratio, not the
  ratio alone.
- Data: [Our World in Data](https://ourworldindata.org/). Datasets used:
  Incidence of malaria (World Health Organization, via World Bank),
  Annual temperature anomalies (Copernicus Climate Change Service).
"""
)

st.divider()
st.caption("By Zaide Montes")
