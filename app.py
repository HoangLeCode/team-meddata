"""Medi-Cal FFS Provider Availability Planner."""

import faulthandler
import os

# Print the Python stack if the process hard-crashes.
faulthandler.enable()

# Work around the pyarrow/mimalloc crash using the system allocator.
os.environ.setdefault("ARROW_DEFAULT_MEMORY_POOL", "system")
import pyarrow as pa  # noqa: E402

try:
    pa.set_memory_pool(pa.system_memory_pool())
except Exception:
    pass

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dashboard_charts import make_income_scatter

from provider_analysis import (
    county_analysis,
    data_quality,
    filter_options,
    income_rate_join,
    load_eligible_data,
    load_acs_income,
    load_provider_data,
    provider_type_chart_subset,
    provider_type_mix,
    specialty_location_comparison,
)


ROOT = Path(__file__).parent
PROVIDER_PATH = ROOT / "data" / "clean" / "providers_clean.parquet"
ELIGIBLE_PATH = ROOT / "eligible_clean.csv"
ACS_INCOME_PATH = ROOT / "data" / "auxiliary" / "ca_county_acs_2024.csv"
COUNTIES_GEOJSON_PATH = ROOT / "data" / "boundaries" / "ca_counties.geojson"

NAVY = "#103B67"
TEAL = "#168A8C"
GOLD = "#C98516"
MUTED = "#607083"

st.set_page_config(
    page_title="Medi-Cal FFS Provider Availability Planner",
    page_icon="✚",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Keep one shared copy in memory and treat it as read-only.
# Load only the columns needed for dashboard calculations.
APP_COLUMNS = [
    "Provider_Number",
    "Service_Location_Number",
    "CountyName",
    "FI_Provider_Type",
    "FI_Provider_Specialty",
    "specialty_status",
    "geo_status",
    "ca_county",
    "ca_county_fips",
]
CATEGORY_COLUMNS = [
    "CountyName",
    "FI_Provider_Type",
    "FI_Provider_Specialty",
    "specialty_status",
    "geo_status",
    "ca_county",
    "ca_county_fips",
]


@st.cache_resource(show_spinner="Loading cleaned provider and eligible data...")
def load_inputs():
    providers = load_provider_data(PROVIDER_PATH)
    providers = providers[APP_COLUMNS].copy()
    for column in CATEGORY_COLUMNS:
        providers[column] = providers[column].astype("category")
    eligible = load_eligible_data(ELIGIBLE_PATH)
    income = load_acs_income(ACS_INCOME_PATH)
    return providers, eligible, income


def _slim_coords(coords, digits=4):
    """Round coordinates and drop repeated points to reduce map size."""
    if isinstance(coords[0], (int, float)):
        return [round(value, digits) for value in coords]
    slimmed = [_slim_coords(part, digits) for part in coords]
    if isinstance(slimmed[0][0], (int, float)):
        deduped = [slimmed[0]]
        for point in slimmed[1:]:
            if point != deduped[-1]:
                deduped.append(point)
        if len(deduped) >= 4:
            if deduped[-1] != deduped[0]:
                deduped.append(deduped[0])
            return deduped
    return slimmed


@st.cache_resource(show_spinner=False)
def load_county_geojson():
    with COUNTIES_GEOJSON_PATH.open(encoding="utf-8") as boundary_file:
        raw = json.load(boundary_file)
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "CENSUS_PLACE_NAME": feature["properties"]["CENSUS_PLACE_NAME"],
                    "CENSUS_GEOID": feature["properties"]["CENSUS_GEOID"],
                },
                "geometry": {
                    "type": feature["geometry"]["type"],
                    "coordinates": _slim_coords(
                        feature["geometry"]["coordinates"]
                    ),
                },
            }
            for feature in raw["features"]
            if feature.get("geometry")
        ],
    }


def geojson_subset(county_geojson, geoids):
    """Include only the counties a map trace actually draws."""
    wanted = set(geoids)
    return {
        "type": "FeatureCollection",
        "features": [
            feature
            for feature in county_geojson["features"]
            if feature["properties"]["CENSUS_GEOID"] in wanted
        ],
    }


@st.cache_data(show_spinner=False)
def get_filter_options():
    providers, eligible, _ = load_inputs()
    return filter_options(providers, eligible)


@st.cache_data(show_spinner=False)
def get_data_quality():
    providers, _, _ = load_inputs()
    return data_quality(providers)


# Cache only the small result tables displayed by the dashboard.
@st.cache_data(show_spinner="Updating results...", max_entries=64)
def get_outputs(specialty, county):
    providers, eligible, income = load_inputs()
    analysis = county_analysis(providers, eligible, specialty)
    table = analysis["county_table"]
    if county != "All counties":
        selection = table[table["CountyName"] == county].copy()
    else:
        selection = table.copy()
    return {
        "county_table": table,
        "priority_counties": analysis["priority_counties"],
        "statewide_median": analysis["statewide_median"],
        "counties_below_median": analysis["counties_below_median"],
        "selected_county": selection.reset_index(drop=True),
        "data_quality": get_data_quality(),
        "provider_type_mix": provider_type_mix(providers, county),
        "income_rate_table": income_rate_join(table, providers, income),
    }


@st.cache_data(show_spinner=False, max_entries=128)
def get_specialty_location_outputs(county, specialties):
    providers, _, _ = load_inputs()
    return specialty_location_comparison(providers, county, specialties)


def pct(value):
    return "N/A" if value is None or pd.isna(value) else f"{value:.2f}%"


def rate(value):
    return "N/A" if value is None or pd.isna(value) else f"{value:.2f}"


def render_chart(figure, **kwargs):
    """Keep chart text readable on the dashboard's fixed light background."""
    text_color = "#1D2B3A"
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=text_color, size=14),
        legend=dict(
            font=dict(color=text_color),
            title=dict(font=dict(color=text_color)),
            bgcolor="white",
        ),
        hoverlabel=dict(
            bgcolor="white",
            bordercolor="#607083",
            font=dict(color=text_color),
        ),
    )
    figure.update_xaxes(
        tickfont=dict(color=text_color),
        title_font=dict(color=text_color),
        gridcolor="#E8EDF2",
        automargin=True,
    )
    figure.update_yaxes(
        tickfont=dict(color=text_color),
        title_font=dict(color=text_color),
        gridcolor="#E8EDF2",
        automargin=True,
    )

    for trace in figure.data:
        if trace.type in {"bar", "scatter", "scattergl"}:
            trace.update(textfont=dict(color=text_color))
        if trace.type == "bar":
            # Outside value labels have a separate font setting.
            trace.update(outsidetextfont=dict(color=text_color))

    # Prevent Streamlit from replacing these colors with its app theme.
    return st.plotly_chart(figure, theme=None, **kwargs)


def make_rate_map(county_table, county_geojson, selected_county="All counties"):
    """Render county availability as a boundary choropleth."""
    county_ids = pd.DataFrame(
        [
            {
                "CountyName": feature["properties"][
                    "CENSUS_PLACE_NAME"
                ].removesuffix(" County"),
                "geoid": feature["properties"]["CENSUS_GEOID"],
            }
            for feature in county_geojson["features"]
        ]
    )
    mapped = county_ids.merge(
        county_table, on="CountyName", how="left", validate="one_to_one"
    )
    valid = mapped.dropna(subset=["locations_per_10k"]).copy()
    unavailable = mapped[mapped["locations_per_10k"].isna()].copy()

    if valid.empty:
        figure = go.Figure()
    else:
        value_max = float(valid["locations_per_10k"].quantile(0.95))
        if value_max <= float(valid["locations_per_10k"].min()):
            value_max = float(valid["locations_per_10k"].min()) + max(
                abs(float(valid["locations_per_10k"].min())) * 0.01,
                1.0,
            )

        figure = px.choropleth_map(
            valid,
            geojson=geojson_subset(county_geojson, valid["geoid"]),
            locations="geoid",
            featureidkey="properties.CENSUS_GEOID",
            color="locations_per_10k",
            color_continuous_scale="RdYlGn",
            range_color=(
                float(valid["locations_per_10k"].min()),
                value_max,
            ),
            map_style="white-bg",
            center={"lat": 37.25, "lon": -119.5},
            zoom=4.9,
            opacity=0.88,
            height=520,
        )
        hover_below = valid["below_median"].map(
            {True: "Yes", False: "No"}
        ).fillna("N/A")

        figure.update_traces(
            marker_line_color="white",
            marker_line_width=0.8,
            customdata=pd.DataFrame(
                {
                    "county": valid["CountyName"],
                    "locations": valid["provider_locations"],
                    "eligibles": valid["eligible_count"],
                    "rate": valid["locations_per_10k"],
                    "below": hover_below,
                }
            ).to_numpy(),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Provider locations: %{customdata[1]:,}<br>"
                "Medi-Cal eligibles: %{customdata[2]:,}<br>"
                "Locations per 10,000: %{customdata[3]:.2f}<br>"
                "Below statewide median: %{customdata[4]}<extra></extra>"
            ),
        )

    if not unavailable.empty:
        eligible_display = unavailable["eligible_count"].map(
            lambda value: "unavailable"
            if pd.isna(value)
            else f"{int(value):,}"
        )
        missing_customdata = pd.DataFrame(
            {
                "county": unavailable["CountyName"],
                "locations": unavailable["provider_locations"].map(
                    lambda value: f"{int(value):,}"
                ),
                "eligibles": eligible_display,
            }
        ).to_numpy()

        figure.add_trace(
            go.Choroplethmap(
                geojson=geojson_subset(
                    county_geojson, unavailable["geoid"]
                ),
                featureidkey="properties.CENSUS_GEOID",
                locations=unavailable["geoid"],
                z=[0] * len(unavailable),
                colorscale=[[0, "#D8DEE6"], [1, "#D8DEE6"]],
                showscale=False,
                marker={"line": {"color": "white", "width": 0.8}},
                customdata=missing_customdata,
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "Provider locations: %{customdata[1]}<br>"
                    "Medi-Cal eligibles: %{customdata[2]}<br>"
                    "Locations per 10,000: unavailable<extra></extra>"
                ),
                showlegend=False,
            )
        )

    if selected_county != "All counties":
        selected = mapped[mapped["CountyName"] == selected_county]
        if not selected.empty:
            figure.add_trace(
                go.Choroplethmap(
                    geojson=geojson_subset(
                        county_geojson, selected["geoid"]
                    ),
                    featureidkey="properties.CENSUS_GEOID",
                    locations=selected["geoid"],
                    z=[1],
                    colorscale=[
                        [0, "rgba(16, 59, 103, 0.12)"],
                        [1, "rgba(16, 59, 103, 0.12)"],
                    ],
                    showscale=False,
                    marker={"line": {"color": NAVY, "width": 3}},
                    hoverinfo="skip",
                    showlegend=False,
                )
            )

    figure.update_layout(
        map={"center": {"lat": 37.25, "lon": -119.5}, "zoom": 4.9},
        dragmode="pan",
        uirevision="county-map",
        margin=dict(l=0, r=0, t=0, b=0),
        coloraxis_colorbar=dict(
            title=dict(
                text="Locations<br>per 10k",
                font=dict(color="#1D2B3A"),
            ),
            thickness=14,
            tickfont=dict(color="#1D2B3A"),
        ),
        paper_bgcolor="white",
        font=dict(color="#1D2B3A"),
    )
    return figure


def make_comparison_chart(
    county_table,
    median,
    priority_names=(),
    selected_county="All counties",
):
    """Rank valid county rates against the statewide median."""
    chart = county_table.dropna(
        subset=["locations_per_10k"]
    ).sort_values("locations_per_10k", ascending=True)

    if chart.empty:
        return None

    priority_names = set(priority_names)
    below = chart["below_median"].fillna(False).astype(bool)
    colors = [
        NAVY if name == selected_county else (
            GOLD if is_below else TEAL
        )
        for name, is_below in zip(chart["CountyName"], below)
    ]
    labels = [
        "0 (no locations)" if value == 0 else (
            f"{value:.2f}"
            if (name in priority_names or name == selected_county)
            else ""
        )
        for name, value in zip(
            chart["CountyName"], chart["locations_per_10k"]
        )
    ]
    delta = (
        chart["locations_per_10k"] - median
        if median is not None
        else chart["locations_per_10k"] * float("nan")
    )

    figure = go.Figure(
        go.Bar(
            x=chart["locations_per_10k"],
            y=chart["CountyName"],
            orientation="h",
            marker_color=colors,
            text=labels,
            textposition="outside",
            textfont=dict(size=12, color="#1D2B3A"),
            constraintext="none",
            cliponaxis=False,
            customdata=pd.DataFrame(
                {
                    "locations": chart["provider_locations"],
                    "eligibles": chart["eligible_count"],
                    "delta": delta,
                }
            ).to_numpy(),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Locations per 10k: %{x:.2f}<br>"
                "Δ vs median: %{customdata[2]:+.2f}<br>"
                "Provider locations: %{customdata[0]:,}<br>"
                "Medi-Cal eligibles: %{customdata[1]:,}<extra></extra>"
            ),
        )
    )

    if median is not None:
        figure.add_vline(
            x=median,
            line_dash="dash",
            line_color=NAVY,
            line_width=2,
            layer="above",
        )
        figure.add_annotation(
            x=median,
            y=1,
            xref="x",
            yref="paper",
            yanchor="bottom",
            text=f"<b>Statewide median: {median:.2f}</b>",
            showarrow=False,
            font=dict(color=NAVY, size=12),
            bgcolor="white",
        )

    figure.update_layout(
        height=max(320, 18 * len(chart) + 110),
        margin=dict(l=0, r=50, t=40, b=50),
        xaxis_title="Provider locations per 10,000 Medi-Cal eligibles",
        yaxis_title=None,
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        bargap=0.25,
        font=dict(color="#1D2B3A"),
    )
    figure.update_xaxes(
        gridcolor="#E8EDF2",
        zeroline=False,
        tickfont=dict(color="#1D2B3A"),
        title_font=dict(color="#1D2B3A"),
    )
    figure.update_yaxes(
        tickfont=dict(color="#1D2B3A", size=11),
        automargin=True,
    )
    return figure


def make_type_mix_chart(type_mix):
    chart = provider_type_chart_subset(type_mix).sort_values(
        "county_pct", ascending=True
    )
    figure = go.Figure()

    figure.add_bar(
        y=chart["provider_type"],
        x=chart["county_pct"],
        name="Selected county",
        orientation="h",
        marker_color=TEAL,
        texttemplate="%{x:.1f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{y}<br>Selected county: %{x:.1f}%<extra></extra>"
        ),
    )
    figure.add_bar(
        y=chart["provider_type"],
        x=chart["statewide_pct"],
        name="California statewide",
        orientation="h",
        marker_color="#8996A5",
        texttemplate="%{x:.1f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{y}<br>California statewide: %{x:.1f}%<extra></extra>"
        ),
    )

    maximum = (
        max(chart["county_pct"].max(), chart["statewide_pct"].max())
        if not chart.empty else 0
    )

    figure.update_layout(
        barmode="group",
        height=max(520, 32 * len(chart)),
        margin=dict(l=0, r=70, t=15, b=35),
        xaxis_title="Share of enrollment records (%)",
        yaxis_title=None,
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title=None,
    )
    figure.update_xaxes(
        gridcolor="#E8EDF2",
        ticksuffix="%",
        zeroline=False,
        range=[0, max(1, maximum * 1.2)],
    )
    figure.update_yaxes(automargin=True)
    return figure


def make_specialty_locations_chart(comparison):
    chart = comparison.sort_values(
        "provider_locations", ascending=True
    )
    figure = go.Figure(
        go.Bar(
            x=chart["provider_locations"],
            y=chart["FI_Provider_Specialty"],
            orientation="h",
            marker_color=TEAL,
            texttemplate="%{x:,}",
            textposition="outside",
            textfont=dict(size=12, color="#1D2B3A"),
            constraintext="none",
            cliponaxis=False,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Unique provider locations: %{x:,}"
                "<extra></extra>"
            ),
        )
    )
    figure.update_layout(
        height=max(320, 50 * len(chart)),
        margin=dict(l=0, r=60, t=15, b=35),
        xaxis_title="Unique provider locations",
        yaxis_title=None,
        plot_bgcolor="white",
        paper_bgcolor="white",
        bargap=0.3,
    )
    figure.update_xaxes(
        gridcolor="#E8EDF2",
        zeroline=False,
        rangemode="tozero",
    )
    figure.update_yaxes(automargin=True)
    return figure


def apply_priority_county_selection():
    selection = st.session_state.get("priority_table")
    rows = selection.selection.rows if selection is not None else []
    county_names = st.session_state.get("priority_county_names", [])
    if rows and rows[0] < len(county_names):
        st.session_state["county_filter"] = county_names[rows[0]]


st.markdown(
    f"""
    <style>
      .stApp {{ background: #F5F7FA; color: #1D2B3A; }}

      label, .stSelectbox label,
      [data-testid="stWidgetLabel"] p, .stMarkdown p {{
        color: #1D2B3A !important;
      }}

      [data-testid="stSidebar"] {{
        background: #FFFFFF;
        border-right: 1px solid #DCE3EA;
      }}

      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] p,
      [data-testid="stSidebar"] span {{
        color: #1D2B3A !important;
      }}

      [data-testid="stMetricLabel"] {{
        color: #556070 !important;
      }}

      [data-testid="stMetricValue"] {{
        color: {NAVY} !important;
      }}

      .hero {{
        background: linear-gradient(100deg, {NAVY}, #15517F);
        border-radius: 12px;
        padding: 1.25rem 1.7rem;
        color: white;
        margin-bottom: 1rem;
      }}
      .hero h1 {{
        font-size: 2rem;
        line-height: 1.15;
        margin: 0;
        color: white !important;
      }}
      .hero p {{
        margin: .3rem 0 0;
        color: #D8E7F3 !important;
        font-size: 1.03rem;
      }}
      .eyebrow {{
        color: {NAVY};
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: .08em;
        font-size: .78rem;
      }}
      .section-title {{
        color: {NAVY};
        font-size: 1.28rem;
        font-weight: 750;
        margin: .1rem 0 .1rem;
      }}
      .section-copy {{
        color: {MUTED};
        margin: 0 0 .75rem;
      }}
      .notice {{
        background: #FFF7E6;
        border-left: 4px solid {GOLD};
        border-radius: 6px;
        padding: .8rem .95rem;
        color: #5D4610;
        font-size: .9rem;
      }}
      .footer {{
        color: #677585;
        font-size: .78rem;
        border-top: 1px solid #DCE3EA;
        padding-top: .65rem;
        margin-top: .5rem;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    load_inputs()

    with st.sidebar:
        st.markdown(
            "<div class='eyebrow'>1 · Filter results</div>",
            unsafe_allow_html=True,
        )
        st.markdown("### Explore access indicator")

        options = get_filter_options()

        county = st.selectbox(
            "County",
            options["counties"],
            index=0,
            key="county_filter",
            help=(
                "Choose one county to highlight it and show its current "
                "result. The statewide median stays fixed."
            ),
        )
        specialty = st.selectbox(
            "Provider specialty",
            options["specialties"],
            index=0,
            help=(
                "Specialty results are exploratory because specialty "
                "values are incomplete."
            ),
        )
        multi_specialties = st.multiselect(
            "Compare specialties in this county",
            options["specialties"][1:],
            key="multi_specialty_filter",
            help=(
                "Independent of the single-specialty rate filter. "
                "Counts distinct locations per specialty."
            ),
        )

        st.selectbox(
            "Population segment",
            ["All Medi-Cal eligibles"],
            disabled=True,
            help=(
                "Fixed to all Medi-Cal eligibles for this version "
                "of the dashboard."
            ),
        )
        st.selectbox(
            "Reporting period",
            ["Latest available month"],
            disabled=True,
            help=(
                "Fixed to the latest available month in the included "
                "eligible-count data."
            ),
        )

        st.markdown(
            "<div class='notice'><b>Specialty is exploratory.</b><br>"
            "Specialty data are incomplete; use it to identify questions for "
            "follow-up, not as a confirmed access measure.</div>",
            unsafe_allow_html=True,
        )

    outputs = get_outputs(specialty, county)
    county_table = outputs["county_table"]
    priority = outputs["priority_counties"]
    st.session_state["priority_county_names"] = (
        priority["CountyName"].tolist()
    )
    quality = outputs["data_quality"]
    median = outputs["statewide_median"]

    st.markdown(
        """
        <div class="hero">
          <h1>Medi-Cal FFS Provider Availability Planner</h1>
          <p>Decision metric: unique FFS provider locations per
          10,000 Medi-Cal eligibles</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    metric_columns = st.columns(4)
    metric_values = [
        (
            "Median rate / 10,000",
            rate(median),
            "Median valid county rate for the selected specialty: "
            "unique FFS provider locations per 10,000 Medi-Cal eligibles. "
            "County selection does not change this benchmark.",
        ),
        (
            "Counties below median",
            outputs["counties_below_median"],
            "Number of counties with a valid rate below the statewide "
            "median for the selected specialty.",
        ),
        (
            "County identified (%)",
            pct(quality["county_identified_pct"]),
            "Share of all provider records with a nonblank county value.",
        ),
        (
            "Specialty missing (%)",
            pct(quality["missing_specialty_pct"]),
            "Share of all provider records with a blank specialty value.",
        ),
    ]
    for column, (label, value, help_text) in zip(
        metric_columns, metric_values
    ):
        with column:
            with st.container(border=True):
                st.metric(label, value, help=help_text)

    left, right = st.columns([1, 1.25], gap="large")

    with left:
        st.markdown(
            "<div class='eyebrow'>2 · Compare relative availability</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='section-title'>"
            "Provider locations per 10k eligibles</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<p class='section-copy'>County fill shows calculated provider "
            "locations per 10,000 eligibles. Hover for the county count, "
            "denominator, rate, and median comparison. Gray counties have "
            "an unavailable rate.</p>",
            unsafe_allow_html=True,
        )

        chart = make_rate_map(
            county_table,
            load_county_geojson(),
            county,
        )
        if chart is None:
            st.info(
                "No counties have both eligible counts and mappable "
                "provider locations for this selection."
            )
        else:
            render_chart(
                chart,
                width="stretch",
                config={"displayModeBar": False, "scrollZoom": True},
            )

    with right:
        st.markdown(
            "<div class='eyebrow'>"
            "3 · Identify counties for follow-up</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='section-title'>"
            "Priority counties for follow-up</div>",
            unsafe_allow_html=True,
        )

        if county != "All counties":
            selected = outputs["selected_county"]
            if not selected.empty:
                row = selected.iloc[0]
                eligible_display = (
                    "unavailable"
                    if pd.isna(row["eligible_count"])
                    else f"{int(row['eligible_count']):,}"
                )
                below = row["below_median"]
                comparison = (
                    "unavailable" if pd.isna(below)
                    else ("below" if below else "at or above")
                )
                st.markdown(
                    f"<div class='notice'><b>Selected county: {county}</b><br>"
                    f"{int(row['provider_locations']):,} provider locations · "
                    f"{eligible_display} Medi-Cal eligibles · "
                    f"<b>{rate(row['locations_per_10k'])}</b> "
                    "locations per 10,000 · "
                    f"{comparison} the statewide median"
                    "</div>",
                    unsafe_allow_html=True,
                )

        st.markdown(
            "<p class='section-copy'>Lowest valid provider-location rate "
            "first. Select a row to show that county's details and highlight "
            "it on the map.</p>",
            unsafe_allow_html=True,
        )

        table = priority[
            [
                "rank",
                "CountyName",
                "provider_locations",
                "eligible_count",
                "locations_per_10k",
                "difference_from_median",
            ]
        ].copy()
        table.columns = [
            "Rank",
            "County",
            "Locations",
            "Eligibles",
            "Rate / 10k",
            "Δ median",
        ]
        table["Locations"] = table["Locations"].map(
            lambda value: f"{int(value):,}"
        )
        table["Eligibles"] = table["Eligibles"].map(
            lambda value: f"{int(value):,}"
        )
        table["Rate / 10k"] = table["Rate / 10k"].map(
            lambda value: f"{value:.2f}"
        )
        table["Δ median"] = table["Δ median"].map(
            lambda value: f"{value:+.2f}"
        )

        st.caption(
            "Lowest valid rate first. Rate is provider locations per "
            "10,000 eligibles; Δ is county rate minus statewide median."
        )
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            key="priority_table",
            on_select=apply_priority_county_selection,
            selection_mode="single-row",
            column_config={
                "Rank": st.column_config.NumberColumn(
                    width=44, format="%d"
                ),
                "County": st.column_config.TextColumn(width=130),
                "Locations": st.column_config.TextColumn(
                    width=86,
                    help="Unique provider service locations for the county.",
                ),
                "Eligibles": st.column_config.TextColumn(
                    width=88,
                    help="All Medi-Cal eligible residents in the county.",
                ),
                "Rate / 10k": st.column_config.TextColumn(
                    width=82,
                    help=(
                        "Provider locations per 10,000 eligible residents."
                    ),
                ),
                "Δ median": st.column_config.TextColumn(
                    width=84,
                    help=(
                        "County rate minus the statewide median, in "
                        "locations per 10,000 eligibles."
                    ),
                ),
            },
        )

    st.markdown(
        "<div class='section-title'>"
        "Where every county sits against the statewide median</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p class='section-copy'>All counties with a valid rate, "
        "lowest at the bottom. "
        "<b style='color:#C98516'>Gold</b> = below the median, "
        "<b style='color:#168A8C'>teal</b> = at or above, "
        "<b style='color:#103B67'>navy</b> = selected county. "
        "The priority counties and your selection are labeled; "
        "hover any bar for details.</p>",
        unsafe_allow_html=True,
    )

    comparison = make_comparison_chart(
        county_table,
        median,
        priority_names=priority["CountyName"].tolist(),
        selected_county=county,
    )
    if comparison is None:
        st.info("No counties have a valid rate for this selection.")
    else:
        render_chart(
            comparison,
            width="stretch",
            config={"displayModeBar": False},
        )

    st.markdown(
        "<div class='section-title'>"
        "Provider-type mix: county and statewide</div>",
        unsafe_allow_html=True,
    )
    (
        type_mix,
        county_type_records,
        statewide_type_records,
    ) = outputs["provider_type_mix"]

    if county == "All counties":
        st.info(
            "Choose a county in the sidebar to compare its provider-type "
            "mix with California statewide."
        )
    else:
        st.caption(
            "Shares count enrollment records, not unique providers or "
            "locations. The statewide baseline always uses all California "
            "records and is independent of the single-specialty filter. "
            "Unknown includes blank provider-type labels."
        )
        if not type_mix.empty:
            render_chart(
                make_type_mix_chart(type_mix),
                width="stretch",
                config={"displayModeBar": False},
            )
            st.caption(
                "Top 10 types by selected-county share, plus Unknown when "
                "needed. Displayed shares may not sum to 100%; percentages "
                "use full-record denominators "
                f"(county: {county_type_records:,}; "
                f"California: {statewide_type_records:,}) "
                "and are not renormalized."
            )

            st.markdown("#### All provider types")
            st.caption(
                f"Search and sort the complete set of {len(type_mix)} "
                "categories, including rare categories and Unknown."
            )
            type_search = st.text_input(
                "Search provider types",
                placeholder="Enter a type name",
                key="provider_type_search",
            )
            sort_column = st.selectbox(
                "Sort provider-type table by",
                [
                    "County share (%)",
                    "Statewide share (%)",
                    "Provider type",
                ],
                key="provider_type_sort_column",
            )
            descending = st.checkbox(
                "Descending order",
                value=True,
                key="provider_type_sort_descending",
            )
            table = type_mix.rename(
                columns={
                    "provider_type": "Provider type",
                    "county_records": "County enrollment records",
                    "county_pct": "County share (%)",
                    "statewide_records": "California enrollment records",
                    "statewide_pct": "Statewide share (%)",
                }
            )[
                [
                    "Provider type",
                    "County enrollment records",
                    "County share (%)",
                    "California enrollment records",
                    "Statewide share (%)",
                ]
            ].copy()

            if type_search.strip():
                table = table[
                    table["Provider type"].str.contains(
                        type_search.strip(),
                        case=False,
                        regex=False,
                    )
                ]

            table = table.sort_values(
                sort_column,
                ascending=not descending,
                kind="stable",
            ).reset_index(drop=True)

            st.caption(
                f"Showing {len(table)} of {len(type_mix)} "
                "provider-type categories."
            )
            st.dataframe(
                table,
                width="stretch",
                height=360,
                hide_index=True,
            )

    st.markdown(
        "<div class='section-title'>"
        "Multiple specialties within one county</div>",
        unsafe_allow_html=True,
    )
    if county == "All counties":
        st.info(
            "Choose a county in the sidebar to compare specialties."
        )
    elif not multi_specialties:
        st.info(
            "Select one or more specialties in the sidebar to compare "
            "their unique provider locations."
        )
    else:
        specialty_counts, specialty_coverage = (
            get_specialty_location_outputs(
                county, tuple(multi_specialties)
            )
        )
        st.caption(
            f"{specialty_coverage['specified_records']:,} of "
            f"{specialty_coverage['total_records']:,} county enrollment "
            "records have specified specialty data "
            f"({pct(specialty_coverage['coverage_pct'])}). "
            "Locations may appear in multiple specialties, so specialty "
            "counts can overlap. This multi-specialty control is "
            "independent of the single-specialty rate filter."
        )
        render_chart(
            make_specialty_locations_chart(specialty_counts),
            width="stretch",
            config={"displayModeBar": False},
        )

    st.markdown(
        "<div class='section-title'>"
        "County income and provider availability</div>",
        unsafe_allow_html=True,
    )
    income_table = outputs["income_rate_table"]
    unavailable_income = int(
        income_table["median_household_income_estimate"].isna().sum()
    )
    st.caption(
        "Use the single-specialty filter to update provider rates on the "
        "vertical axis. County selection highlights that county while "
        "keeping all other counties visible. Median household income "
        "describes all county households, not specifically Medi-Cal "
        "households. Provider snapshot timing is unverified; provider "
        "and ACS periods differ, and this association does not establish "
        "causation. ACS 2024 covers 2020–2024."
    )
    if unavailable_income:
        st.warning(
            "Income unavailable or suppressed for "
            f"{unavailable_income} county(ies); those points are omitted "
            "from the scatterplot."
        )
    if income_table["locations_per_10k"].notna().any():
        render_chart(
            make_income_scatter(
                income_table,
                county if county != "All counties" else None,
            ),
            width="stretch",
            config={"displayModeBar": False},
        )

    st.markdown(
        "<div class='section-title'>"
        "Key Findings & Recommendations</div>",
        unsafe_allow_html=True,
    )
    st.caption(f"Current specialty: {specialty}")

    if county == "All counties":
        col1, col2 = st.columns(2)
        col1.metric("Statewide median", rate(median))
        col2.metric(
            "Counties below median",
            outputs["counties_below_median"],
        )
    else:
        selected_rows = outputs["selected_county"]
        if not selected_rows.empty:
            selected_rate = selected_rows.iloc[0]["locations_per_10k"]
            col1, col2, col3 = st.columns(3)
            col1.metric("Selected county rate", rate(selected_rate))
            col2.metric("Statewide median", rate(median))

            if pd.notna(selected_rate) and pd.notna(median):
                difference = selected_rate - median
                col3.metric(
                    "Difference from median",
                    f"{difference:+.2f}",
                )
                if difference < 0:
                    st.markdown(
                        f"**County availability:** {county} is below "
                        "the statewide median and may warrant "
                        "further investigation."
                    )
                else:
                    st.markdown(
                        f"**County availability:** {county} is at "
                        "or above the statewide median."
                    )
            else:
                col3.metric("Difference from median", "N/A")
                st.info("County comparison is unavailable.")

    priority_names = priority["CountyName"].head(5).tolist()
    if priority_names:
        st.markdown(
            "**Priority counties for follow-up:** "
            + ", ".join(priority_names)
            + "."
        )
    else:
        st.markdown(
            "**Priority counties for follow-up:** "
            "No priority counties identified for this selection."
        )

    valid_income = income_table.dropna(
        subset=[
            "median_household_income_estimate",
            "locations_per_10k",
        ]
    )
    n_counties = len(valid_income)

    if n_counties >= 2:
        income_corr = valid_income[
            "median_household_income_estimate"
        ].corr(valid_income["locations_per_10k"])

        if pd.notna(income_corr):
            if income_corr >= 0.1:
                relationship = "a positive relationship"
            elif income_corr <= -0.1:
                relationship = "a negative relationship"
            else:
                relationship = "little linear relationship"

            st.markdown(
                "**Income relationship:** Household income and "
                f"provider availability show {relationship} "
                f"(Pearson r = {income_corr:.2f}, "
                f"n = {n_counties} counties)."
            )
        else:
            st.markdown(
                "**Income relationship:** Correlation is unavailable."
            )
    else:
        st.markdown(
            "**Income relationship:** Insufficient data "
            "to calculate correlation."
        )

    st.markdown(
        "**Recommended action:** Further investigate counties "
        "with low relative provider availability while considering "
        "population needs and data limitations."
    )
    st.caption(
        "Rates are measured per 10,000 Medi-Cal eligibles. "
        "These findings are exploratory, do not establish "
        "causation, and do not confirm provider shortages."
    )
    st.markdown(
        """
        <div class="notice">
          <b>Data quality and interpretation:</b> Provider data covers enrolled
          Medi-Cal Fee-for-Service listings only. Specialty values are
          incomplete, so specialty views are exploratory. Low relative
          availability is a signal for human follow-up, not a confirmed
          provider shortage. The denominator includes all Medi-Cal eligibles;
          it does not describe the managed-care network or appointment
          availability.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="footer">
          <b>Scope:</b> Medi-Cal Fee-for-Service provider listings only.
          This indicator does not measure appointment availability,
          total provider capacity, travel time, language match, whether
          providers accept new patients, or Managed Care access.<br>
          County rates use the latest available eligible-population month.
          The provider extract's snapshot date could not be verified from
          the available source metadata; its latest enrollment-effective
          date is not treated as a snapshot date. Income estimates are
          the 2020–2024 ACS period. County outlines use the California
          Department of Technology's public
          <a href="https://publish.data.ca.gov/dataset/california-county-boundaries-and-identifiers">county boundary dataset</a>.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        f"Running Streamlit {st.__version__} · "
        f"pyarrow {pa.__version__} · pandas {pd.__version__}"
    )

except Exception as e:
    st.error("⚠️ App crashed during startup:")
    st.exception(e)
    import traceback
    st.code(traceback.format_exc())
