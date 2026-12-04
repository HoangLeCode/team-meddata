"""Chart builders used by the Medi-Cal provider availability dashboard."""

import pandas as pd
import plotly.graph_objects as go


def make_income_scatter(income_table, selected_county):
    """Plot all counties with values needed to interpret each point in hover."""
    plotted = income_table.dropna(subset=["median_household_income_estimate", "locations_per_10k"]).copy()
    if plotted.empty:
        return go.Figure()
    plotted["selected"] = plotted["CountyName"].eq(selected_county)
    figure = go.Figure()
    for is_selected, label, color, size in [
        (False, "Other counties", "#8996A5", 10),
        (True, "Selected county", "#C98516", 15),
    ]:
        group = plotted[plotted["selected"] == is_selected]
        if group.empty:
            continue
        custom = pd.DataFrame({
            "County": group["CountyName"].astype(str),
            "ACS period": group["acs_period"],
            "90% MOE": group["median_household_income_moe"].map(
                lambda value: f"±${value:,.0f}" if pd.notna(value) else "unavailable"
            ),
            "Provider locations": group["provider_locations"].map(
                lambda value: f"{int(value):,}" if pd.notna(value) else "unavailable"
            ),
            "Eligibles": group["eligible_count"].map(
                lambda value: f"{int(value):,}" if pd.notna(value) else "unavailable"
            ),
        }).to_numpy()
        figure.add_trace(go.Scatter(
            x=group["median_household_income_estimate"],
            y=group["locations_per_10k"], mode="markers", name=label,
            marker={"color": color, "size": size, "line": {"color": "white", "width": 1}},
            customdata=custom,
            hovertemplate=("<b>%{customdata[0]}</b><br>Median household income: $%{x:,.0f}"
                           "<br>Income margin of error: %{customdata[2]} (90% confidence)"
                           "<br>Provider locations: %{customdata[3]}"
                           "<br>Medi-Cal eligibles: %{customdata[4]}"
                           "<br>Provider locations per 10,000 eligibles: %{y:.2f}"
                           "<br>ACS period: %{customdata[1]}<extra></extra>"),
        ))
    figure.update_layout(height=520, margin=dict(l=0, r=20, t=12, b=30),
                         xaxis_title="Median household income (2024 dollars)",
                         yaxis_title="Provider locations per 10,000 Medi-Cal eligibles",
                         plot_bgcolor="white", paper_bgcolor="white", legend_title=None)
    figure.update_xaxes(tickprefix="$", tickformat=",.0f", gridcolor="#E8EDF2")
    figure.update_yaxes(gridcolor="#E8EDF2", zeroline=False)
    return figure
