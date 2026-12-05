
"""Chart builders used by the Medi-Cal provider availability dashboard."""

import pandas as pd
import plotly.graph_objects as go


def make_income_scatter(income_table, selected_county):
    """Plot county income and provider availability with trend analysis."""

    plotted = income_table.dropna(
        subset=[
            "median_household_income_estimate",
            "locations_per_10k"
        ]
    ).copy()

    if plotted.empty:
        return go.Figure()

    plotted["selected"] = plotted["CountyName"].eq(selected_county)

    figure = go.Figure()

    # Calculate Pearson correlation
    x = plotted["median_household_income_estimate"]
    y = plotted["locations_per_10k"]

    n = len(plotted)
    correlation = x.corr(y)

    # Add linear regression trend line
    if n >= 2 and x.nunique() > 1:
        slope = x.cov(y) / x.var()
        intercept = y.mean() - slope * x.mean()

        x_line = [x.min(), x.max()]
        y_line = [
            slope * value + intercept
            for value in x_line
        ]

        figure.add_trace(go.Scatter(
            x=x_line,
            y=y_line,
            mode="lines",
            name="Linear trend",
            line=dict(
                color="#168A8C",
                width=3,
                dash="dash"
            ),
            hoverinfo="skip"
        ))

    # Add county scatter points
    for is_selected, label, color, size in [
        (False, "Other counties", "#8996A5", 10),
        (True, "Selected county", "#C98516", 15),
    ]:
        group = plotted[
            plotted["selected"] == is_selected
        ]

        if group.empty:
            continue

        custom = pd.DataFrame({
            "County": group["CountyName"].astype(str),

            "ACS period": group["acs_period"],

            "90% MOE": group[
                "median_household_income_moe"
            ].map(
                lambda value: f"±${value:,.0f}"
                if pd.notna(value) else "unavailable"
            ),

            "Provider locations": group[
                "provider_locations"
            ].map(
                lambda value: f"{int(value):,}"
                if pd.notna(value) else "unavailable"
            ),

            "Eligibles": group[
                "eligible_count"
            ].map(
                lambda value: f"{int(value):,}"
                if pd.notna(value) else "unavailable"
            ),
        }).to_numpy()

        figure.add_trace(go.Scatter(
            x=group["median_household_income_estimate"],
            y=group["locations_per_10k"],
            mode="markers",
            name=label,

            marker=dict(
                color=color,
                size=size,
                line=dict(color="white", width=1)
            ),

            customdata=custom,

            hovertemplate=(
                "<b>%{customdata[0]}</b>"
                "<br>Median household income: $%{x:,.0f}"
                "<br>Income margin of error: %{customdata[2]} (90% confidence)"
                "<br>Provider locations: %{customdata[3]}"
                "<br>Medi-Cal eligibles: %{customdata[4]}"
                "<br>Provider locations per 10,000 eligibles: %{y:.2f}"
                "<br>ACS period: %{customdata[1]}"
                "<extra></extra>"
            ),
        ))

    # Add correlation summary
    correlation_text = (
        f"{correlation:.2f}"
        if pd.notna(correlation)
        else "Unavailable"
    )

    figure.add_annotation(
        x=0.02,
        y=0.98,
        xref="paper",
        yref="paper",
        xanchor="left",
        yanchor="top",
        text=(
            f"<b>Pearson correlation (r): {correlation_text}</b>"
            f"<br>Counties included: {n}"
            "<br>Correlation does not imply causation."
        ),
        showarrow=False,
        align="left",
        bgcolor="rgba(255,255,255,0.95)",
        bordercolor="#DCE3EA",
        borderwidth=1,
        borderpad=8,
        font=dict(
            size=12,
            color="#1D2B3A"
        )
    )

    figure.update_layout(
        height=520,
        margin=dict(l=0, r=20, t=12, b=30),
        xaxis_title="Median household income (2024 dollars)",
        yaxis_title="Provider locations per 10,000 Medi-Cal eligibles",
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title=None
    )

    figure.update_xaxes(
        tickprefix="$",
        tickformat=",.0f",
        gridcolor="#E8EDF2"
    )

    figure.update_yaxes(
        gridcolor="#E8EDF2",
        zeroline=False
    )

    return figure
