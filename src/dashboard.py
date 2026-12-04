"""Reproducible snapshot stage, adapted from original notebook cells 54."""
from .common import display

def run(anomaly_engine_df, economic_lag_engine_df, financial_kpi_v2_df, pd, revenue_growth_v2_df, rolling_analysis_df, ttm_analysis_v2_df, work_dir):
    # Original notebook cell 54
    # PHASE 11A: INTERACTIVE EXECUTIVE INTELLIGENCE DASHBOARD

    import plotly.graph_objects as go
    import plotly.io as pio

    from pathlib import Path
    from uuid import uuid4
    from html import escape


    # STEP 1: Dashboard configuration

    dashboard_colors = {
        "AMAT": "#4778C7",
        "KLAC": "#D69A42",
        "LRCX": "#198F78"
    }

    dashboard_names = {
        "AMAT": "Applied Materials",
        "KLAC": "KLA Corporation",
        "LRCX": "Lam Research"
    }

    dashboard_figures = []

    dashboard_keys = [
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]


    # STEP 2: Integrate executive financial scorecard

    executive_dashboard_df = revenue_growth_v2_df.merge(

        ttm_analysis_v2_df[
            dashboard_keys + [
                "TTM_Revenue_Billions",
                "TTM_YoY_Growth_Pct",
                "Three_Peer_Revenue_Share_Pct"
            ]
        ],

        on=dashboard_keys,
        validate="one_to_one"

    ).merge(

        financial_kpi_v2_df[
            dashboard_keys + [
                "Gross_Margin_Pct",
                "Operating_Margin_Pct",
                "Net_Margin_Pct",
                "FCF_Margin_Pct",
                "Operating_Income_Method"
            ]
        ],

        on=dashboard_keys,
        validate="one_to_one"
    )

    assert len(executive_dashboard_df) == 105

    executive_dashboard_df["Quarter_End"] = pd.to_datetime(
        executive_dashboard_df["Quarter_End"]
    )

    executive_dashboard_df = executive_dashboard_df.sort_values(
        ["Ticker", "Quarter_End"]
    )

    latest_dashboard_df = (
        executive_dashboard_df.groupby("Ticker").tail(1)
    )

    assert len(latest_dashboard_df) == 3

    lam_dashboard = latest_dashboard_df[
        latest_dashboard_df["Ticker"].eq("LRCX")
    ].iloc[0]


    # STEP 3: Reusable Plotly chart formatting function

    def format_dashboard_chart(fig, title, y_label):

        fig.update_layout(

            title=title,

            template="plotly_white",

            height=420,

            margin=dict(l=55, r=30, t=65, b=80),

            font=dict(
                family="Arial",
                size=12,
                color="#25364D"
            ),

            yaxis_title=y_label,

            legend=dict(
                orientation="h",
                y=-0.20
            ),

            hovermode="closest"
        )

        return fig


    # STEP 4: Reusable comparative time-series chart

    def create_peer_chart(data, metric, title, y_label):

        fig = go.Figure()

        for ticker, group in data.groupby("Ticker"):

            group = group.sort_values("Quarter_End")

            fig.add_trace(

                go.Scatter(

                    x=group["Quarter_End"],

                    y=group[metric],

                    mode="lines",

                    name=dashboard_names[ticker],

                    line=dict(
                        color=dashboard_colors[ticker],
                        width=2.5
                    ),

                    connectgaps=False
                )
            )

        return format_dashboard_chart(
            fig, title, y_label
        )


    # CHART 1: Historical TTM revenue

    dashboard_figures.append(

        create_peer_chart(

            executive_dashboard_df,

            "TTM_Revenue_Billions",

            "Trailing Twelve-Month Revenue",

            "Revenue (USD billions)"
        )
    )


    # CHART 2: Historical YoY revenue growth

    dashboard_figures.append(

        create_peer_chart(

            executive_dashboard_df,

            "YoY_Growth_Pct",

            "Historical Revenue Growth",

            "YoY growth (%)"
        )
    )


    # CHART 3: Latest profitability benchmarking

    profitability_fig = go.Figure()

    profitability_metrics = {

        "Gross_Margin_Pct": "Gross margin",

        "Operating_Margin_Pct": "Operating margin",

        "Net_Margin_Pct": "Net margin",

        "FCF_Margin_Pct": "FCF margin"
    }

    for _, row in latest_dashboard_df.iterrows():

        ticker = row["Ticker"]

        profitability_fig.add_trace(

            go.Bar(

                x=list(profitability_metrics.values()),

                y=[
                    row[metric]
                    for metric in profitability_metrics
                ],

                name=dashboard_names[ticker],

                marker_color=dashboard_colors[ticker],

                text=[
                    f"{row[metric]:.1f}%"
                    for metric in profitability_metrics
                ],

                textposition="auto"
            )
        )

    profitability_fig.update_layout(barmode="group")

    dashboard_figures.append(

        format_dashboard_chart(

            profitability_fig,

            "Latest Profitability Benchmark",

            "Margin (%)"
        )
    )


    # CHART 4: Rolling revenue growth volatility

    dashboard_figures.append(

        create_peer_chart(

            rolling_analysis_df,

            "Rolling_Volatility_8Q",

            "Eight-Quarter Growth Volatility",

            "Standard deviation (percentage points)"
        )
    )


    # CHART 5: Lam Research financial anomaly monitoring

    lam_monitoring_df = anomaly_engine_df[

        anomaly_engine_df["Ticker"].eq("LRCX")

        & anomaly_engine_df["Metric"].eq("YoY_Growth_Pct")

    ].sort_values("Quarter_End").copy()


    monitoring_fig = go.Figure()

    # Lower detection boundary

    monitoring_fig.add_trace(

        go.Scatter(

            x=lam_monitoring_df["Quarter_End"],

            y=lam_monitoring_df["IQR_Lower_Bound"],

            mode="lines",

            line=dict(width=0),

            showlegend=False,

            hoverinfo="skip"
        )
    )

    # Upper boundary and shaded detection region

    monitoring_fig.add_trace(

        go.Scatter(

            x=lam_monitoring_df["Quarter_End"],

            y=lam_monitoring_df["IQR_Upper_Bound"],

            mode="lines",

            fill="tonexty",

            fillcolor="rgba(71,120,199,0.15)",

            line=dict(width=0),

            name="Historical IQR boundaries"
        )
    )

    # Actual growth

    monitoring_fig.add_trace(

        go.Scatter(

            x=lam_monitoring_df["Quarter_End"],

            y=lam_monitoring_df["Current_Value"],

            mode="lines",

            line=dict(
                color="#198F78",
                width=2.5
            ),

            name="Actual YoY growth"
        )
    )

    # Historical baseline

    monitoring_fig.add_trace(

        go.Scatter(

            x=lam_monitoring_df["Quarter_End"],

            y=lam_monitoring_df["Historical_Median"],

            mode="lines",

            line=dict(
                color="#758399",
                dash="dash"
            ),

            name="Prior 8Q median"
        )
    )

    # Financial alert markers

    alert_styles = {

        "WATCH": ("circle", "#D6AE48"),

        "ELEVATED": ("diamond", "#E38B38"),

        "HIGH_PRIORITY": ("x", "#BF4545")
    }

    for severity, (symbol, color) in alert_styles.items():

        alerts = lam_monitoring_df[

            lam_monitoring_df["Alert_Severity"].eq(
                severity
            )
        ]

        monitoring_fig.add_trace(

            go.Scatter(

                x=alerts["Quarter_End"],

                y=alerts["Current_Value"],

                mode="markers",

                marker=dict(
                    symbol=symbol,
                    size=11,
                    color=color
                ),

                name=severity.replace("_", " ").title(),

                customdata=alerts[[
                    "Standard_Z_Score",
                    "Modified_Z_Score"
                ]].to_numpy(dtype=float),

                hovertemplate=(

                    "%{x|%Y-%m-%d}<br>"

                    "Growth: %{y:.2f}%<br>"

                    "Z-score: %{customdata[0]:.2f}<br>"

                    "Modified Z: %{customdata[1]:.2f}"

                    "<extra></extra>"
                )
            )
        )

    dashboard_figures.append(

        format_dashboard_chart(

            monitoring_fig,

            "Lam Research — Statistical Exception Monitoring",

            "YoY revenue growth (%)"
        )
    )


    # CHART 6: Economic lead-lag correlation heatmap

    dashboard_lag_matrix = (

        economic_lag_engine_df[

            economic_lag_engine_df["Ticker"].eq("LRCX")

            & economic_lag_engine_df["Target"]
              .eq("YoY_Growth_Pct")

        ].pivot(

            index="Economic_Indicator",

            columns="Lag_Quarters",

            values="Pearson_R"

        ).reindex(columns=range(-4, 5))
    )

    dashboard_lag_labels = {

        "Capacity_Utilization_Pct":
            "Utilization level",

        "Capacity_Utilization_YoY_Change_Pp":
            "Utilization YoY change",

        "IP_YoY_Growth_Pct":
            "Production YoY growth"
    }

    lag_heatmap_fig = go.Figure(

        go.Heatmap(

            z=dashboard_lag_matrix.to_numpy(),

            x=list(dashboard_lag_matrix.columns),

            y=[
                dashboard_lag_labels[x]
                for x in dashboard_lag_matrix.index
            ],

            colorscale="RdBu_r",

            zmin=-1,

            zmax=1,

            text=dashboard_lag_matrix.round(3).to_numpy(),

            texttemplate="%{text}",

            colorbar=dict(title="Pearson r"),

            hovertemplate=(

                "%{y}<br>"

                "Lag: %{x} quarters<br>"

                "Correlation: %{z:.3f}"

                "<extra></extra>"
            )
        )
    )

    lag_heatmap_fig = format_dashboard_chart(

        lag_heatmap_fig,

        "Lam Research — Economic Lead-Lag Intelligence",

        ""
    )

    lag_heatmap_fig.update_layout(

        xaxis_title="Positive lag = economic indicator leads",

        xaxis=dict(
            tickmode="linear",
            dtick=1
        ),

        margin=dict(l=165, r=40, t=65, b=70)
    )

    dashboard_figures.append(lag_heatmap_fig)


    # STEP 5: Validate dashboard components

    assert len(dashboard_figures) == 6

    assert dashboard_lag_matrix.shape == (3, 9)

    assert latest_dashboard_df["Revenue"].notna().all()


    # STEP 6: Generate the executive scorecard table

    scorecard_df = latest_dashboard_df[[

        "Ticker",

        "Quarter_End",

        "Revenue_Billions",

        "TTM_Revenue_Billions",

        "YoY_Growth_Pct",

        "Operating_Margin_Pct",

        "FCF_Margin_Pct"

    ]].copy()

    scorecard_df["Quarter_End"] = (
        scorecard_df["Quarter_End"].dt.strftime("%Y-%m-%d")
    )

    scorecard_df = scorecard_df.rename(columns={

        "Ticker": "Company",

        "Quarter_End": "Period end",

        "Revenue_Billions": "Revenue ($B)",

        "TTM_Revenue_Billions": "TTM revenue ($B)",

        "YoY_Growth_Pct": "YoY growth (%)",

        "Operating_Margin_Pct": "Operating margin (%)",

        "FCF_Margin_Pct": "FCF margin (%)"
    })

    scorecard_html = scorecard_df.round(2).to_html(

        index=False,

        classes="scorecard",

        border=0,

        na_rep="N/A"
    )


    # STEP 7: Retrieve actual economic research result

    lam_leading_result = economic_lag_engine_df[

        economic_lag_engine_df["Ticker"].eq("LRCX")

        & economic_lag_engine_df["Target"]
          .eq("YoY_Growth_Pct")

        & economic_lag_engine_df["Economic_Indicator"]
          .eq("Capacity_Utilization_YoY_Change_Pp")

        & economic_lag_engine_df["Lag_Quarters"].eq(1)
    ]

    assert len(lam_leading_result) == 1

    lam_leading_r = lam_leading_result["Pearson_R"].iloc[0]


    # STEP 8: Convert Plotly charts to standalone HTML
    # Embed Plotly once so the file works offline.

    chart_html_parts = []

    for index, figure in enumerate(dashboard_figures):

        chart_html = pio.to_html(

            figure,

            full_html=False,

            include_plotlyjs=(index == 0),

            config={

                "responsive": True,

                "displaylogo": False
            }
        )

        chart_html_parts.append(

            '<section class="panel">'

            + chart_html

            + '</section>'
        )

    all_charts_html = "\n".join(chart_html_parts)


    # STEP 9: Design executive dashboard HTML

    dashboard_html = f"""
    <!DOCTYPE html>
    <html lang="en">

    <head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <title>Semiconductor Competitive Intelligence</title>

    <style>

    * {{
        box-sizing: border-box;
    }}

    body {{
        margin: 0;
        background: #F1F4F8;
        color: #25364D;
        font-family: Arial, sans-serif;
    }}

    header {{
        padding: 36px;
        background: #10243E;
        color: white;
    }}

    header h1 {{
        margin: 10px 0;
        font-size: 32px;
    }}

    header p {{
        color: #B7C8DD;
        line-height: 1.6;
    }}

    main {{
        max-width: 1500px;
        margin: auto;
        padding: 24px;
    }}

    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 16px;
        margin-bottom: 24px;
    }}

    .kpi {{
        background: white;
        padding: 24px;
        border-radius: 12px;
        border-top: 4px solid #198F78;
    }}

    .kpi strong {{
        display: block;
        font-size: 30px;
        margin-top: 12px;
    }}

    .kpi span {{
        color: #697A90;
        font-size: 13px;
    }}

    .panel {{
        min-width: 0;
        overflow: hidden;
        background: white;
        border: 1px solid #DEE5ED;
        border-radius: 12px;
        padding: 16px;
    }}

    .chart-grid {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        margin-top: 20px;
    }}

    .scorecard-container {{
        overflow-x: auto;
    }}

    .scorecard {{
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }}

    .scorecard th,
    .scorecard td {{
        padding: 14px;
        text-align: left;
        border-bottom: 1px solid #E2E8F0;
    }}

    .scorecard th {{
        background: #EDF2F7;
    }}

    .notes {{
        line-height: 1.7;
        margin-top: 24px;
    }}

    footer {{
        padding: 24px;
        text-align: center;
        font-size: 13px;
        color: #697A90;
    }}

    @media (max-width: 900px) {{

        .chart-grid {{
            grid-template-columns: 1fr;
        }}

        .kpi-grid {{
            grid-template-columns: 1fr 1fr;
        }}
    }}

    @media (max-width: 500px) {{

        .kpi-grid {{
            grid-template-columns: 1fr;
        }}
    }}

    </style>

    </head>

    <body>

    <header>

    <div>QUANTITATIVE RESEARCH PORTFOLIO</div>

    <h1>Semiconductor Competitive Intelligence</h1>

    <p>
    Financial performance, statistical exception monitoring
    and economic lead-lag analysis<br>
    Research window: 2018–2026 |
    SEC EDGAR and Federal Reserve Economic Data
    </p>

    </header>

    <main>

    <h2>Lam Research — Executive Overview</h2>

    <div class="kpi-grid">

    <div class="kpi">
    <span>Trailing four-quarter revenue</span>
    <strong>${lam_dashboard["TTM_Revenue_Billions"]:.2f}B</strong>
    </div>

    <div class="kpi">
    <span>Quarterly YoY revenue growth</span>
    <strong>{lam_dashboard["YoY_Growth_Pct"]:.2f}%</strong>
    </div>

    <div class="kpi">
    <span>Quarterly free cash flow margin</span>
    <strong>{lam_dashboard["FCF_Margin_Pct"]:.2f}%</strong>
    </div>

    <div class="kpi">
    <span>Utilization change — 1Q lead correlation</span>
    <strong>{lam_leading_r:.3f}</strong>
    </div>

    </div>

    <section class="panel scorecard-container">

    <h2>Competitive Financial Scorecard</h2>

    {scorecard_html}

    <p>
    Latest observations in the collected dataset.
    Corporate reporting period dates differ.
    </p>

    </section>

    <div class="chart-grid">

    {all_charts_html}

    </div>

    <section class="panel notes">

    <h2>Research Methodology and Limitations</h2>

    <p>
    The project integrates SEC XBRL financial disclosures
    with FRED industrial production and capacity
    utilization series using Python and SQLite.
    </p>

    <p>
    Financial coverage: 96% across the primary research
    window. Missing observations remain unavailable
    rather than being replaced with zero.
    </p>

    <p>
    KLA operating income includes provisional reconstructed
    subtotals. Historical income definitions and capital
    expenditure classifications require comparability review.
    </p>

    <p>
    Statistical alerts use prior eight-quarter baselines,
    standard Z-scores, modified Z-scores and IQR boundaries.
    Alert classifications indicate unusualness rather
    than financial errors or calibrated probabilities.
    </p>

    <p>
    Economic lead-lag correlations are exploratory.
    The fixed YoY common sample contains 27 quarters,
    ending in 2025 Q3. Positive lags do not establish
    causality or validated forecasting performance.
    </p>

    <p>
    FRED indicators measure U.S. manufacturing activity,
    whereas the analyzed companies operate globally.
    Historical revisions and publication delays must be
    addressed before predictive backtesting.
    </p>

    <p>
    Financial disclosure cutoff: December 3, 2026.
    The latest captured Applied Materials financial
    period ends in July 2026.
    </p>

    </section>

    </main>

    <footer>

    Independent research portfolio |
    Python, SQL, Statistics and Applied Economics

    </footer>

    </body>

    </html>
    """


    # STEP 10: Export standalone dashboard

    dashboard_path = Path(

        str(work_dir / "Semiconductor_Intelligence_Dashboard_")

        + uuid4().hex[:6]

        + ".html"
    )

    dashboard_path.write_text(

        dashboard_html,

        encoding="utf-8"
    )

    assert dashboard_path.exists()

    assert dashboard_path.stat().st_size > 0


    print("EXECUTIVE DASHBOARD DEVELOPMENT")
    print("=" * 60)

    print("Interactive charts:", len(dashboard_figures))

    print("Executive scorecard companies:",
          len(latest_dashboard_df))

    print("Underlying company-quarter records:",
          len(executive_dashboard_df))

    print("Dashboard file:", dashboard_path)

    print(
        "Dashboard size (MB):",
        round(dashboard_path.stat().st_size / 1e6, 2)
    )

    print("\nDashboard component validation: PASS")

    print("HTML export: PASS")

    print("PHASE 11A: COMPLETE")
    return {'dashboard_figures': dashboard_figures, 'dashboard_path': dashboard_path}
