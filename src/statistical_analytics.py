"""Reproducible snapshot stage, adapted from original notebook cells 41, 42, 43, 44, 45, 46, 47."""
from .common import display

import pandas as pd
import numpy as np

def calculate_descriptive_statistics(series):

    clean = (

        pd.to_numeric(series, errors="coerce")

        .replace([np.inf, -np.inf], np.nan)

        .dropna()
    )

    n = len(clean)

    mean = clean.mean()

    median = clean.median()

    variance = clean.var(ddof=1)

    std_dev = clean.std(ddof=1)

    q1 = clean.quantile(0.25)

    q3 = clean.quantile(0.75)

    return {

        "Observations": n,

        "Missing": len(series) - n,

        "Coverage_Pct": 100 * n / len(series),

        "Mean": mean,

        "Median": median,

        "Sample_Variance": variance,

        "Sample_Std_Dev": std_dev,

        "Minimum": clean.min(),

        "P10": clean.quantile(0.10),

        "Q1": q1,

        "Q3": q3,

        "P90": clean.quantile(0.90),

        "Maximum": clean.max(),

        "Range": clean.max() - clean.min(),

        "IQR": q3 - q1,

        "Skewness": (
            clean.skew()
            if n >= 3 else np.nan
        ),

        "Excess_Kurtosis": (
            clean.kurt()
            if n >= 4 else np.nan
        )
    }


def calculate_mad(values):

    median = np.median(values)

    return np.median(
        np.abs(values - median)
    )



def run(financial_kpi_v2_df, revenue_growth_v2_df):
    # Original notebook cell 41
    # PHASE 9A: ADVANCED DESCRIPTIVE STATISTICS ENGINE

    import pandas as pd
    import numpy as np
    import matplotlib.pyplot as plt


    # STEP 1: Protect existing analytical datasets

    growth_backup_9a_df = revenue_growth_v2_df.copy(
        deep=True
    )

    kpi_backup_9a_df = financial_kpi_v2_df.copy(
        deep=True
    )


    # STEP 2: Integrate growth and profitability data

    statistical_keys = [
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]

    statistical_base_df = (
        growth_backup_9a_df.merge(

            kpi_backup_9a_df[

                statistical_keys + [
                    "Gross_Margin_Pct",
                    "Operating_Margin_Pct",
                    "Net_Margin_Pct",
                    "FCF_Margin_Pct",
                    "R_and_D_Intensity_Pct"
                ]
            ],

            on=statistical_keys,

            how="inner",

            validate="one_to_one"
        )
    )

    statistical_base_df["Quarter_End"] = pd.to_datetime(
        statistical_base_df["Quarter_End"]
    )

    statistical_base_df = (
        statistical_base_df
        .sort_values(["Ticker", "Quarter_End"])
        .reset_index(drop=True)
    )


    # STEP 3: Validate integrated dataset

    assert len(statistical_base_df) == 105

    assert statistical_base_df.groupby(
        "Ticker"
    ).size().eq(35).all()

    assert not statistical_base_df.duplicated(
        statistical_keys
    ).any()


    # STEP 4: Define quantitative research variables

    statistical_metrics = [

        "Revenue_Billions",

        "QoQ_Growth_Pct",

        "YoY_Growth_Pct",

        "Gross_Margin_Pct",

        "Operating_Margin_Pct",

        "Net_Margin_Pct",

        "FCF_Margin_Pct",

        "R_and_D_Intensity_Pct"
    ]


    # STEP 5: Build reusable statistical function



    # STEP 6: Calculate statistics for each company

    descriptive_records = []

    for ticker, group in statistical_base_df.groupby(
        "Ticker"
    ):

        for metric in statistical_metrics:

            statistics = calculate_descriptive_statistics(
                group[metric]
            )

            descriptive_records.append({

                "Ticker": ticker,

                "Metric": metric,

                **statistics
            })


    descriptive_stats_df = pd.DataFrame(
        descriptive_records
    )


    # STEP 7: Statistical quality assurance

    assert len(descriptive_stats_df) == (
        3 * len(statistical_metrics)
    )

    assert (
        descriptive_stats_df["Observations"]
        + descriptive_stats_df["Missing"]
    ).eq(35).all()

    valid_variance = descriptive_stats_df[
        "Sample_Variance"
    ].notna()

    np.testing.assert_allclose(

        descriptive_stats_df.loc[
            valid_variance,
            "Sample_Variance"
        ],

        np.square(
            descriptive_stats_df.loc[
                valid_variance,
                "Sample_Std_Dev"
            ]
        ),

        rtol=1e-10,

        atol=1e-10
    )


    # STEP 8: Revenue growth distribution analysis

    print("ADVANCED DESCRIPTIVE STATISTICS")
    print("=" * 60)

    print("Company-quarter observations:",
          len(statistical_base_df))

    print("Statistical variables:",
          len(statistical_metrics))

    print("Company-metric combinations:",
          len(descriptive_stats_df))


    print("\nYEAR-OVER-YEAR REVENUE GROWTH STATISTICS")

    display(

        descriptive_stats_df[
            descriptive_stats_df["Metric"]
            .eq("YoY_Growth_Pct")
        ][[

            "Ticker",
            "Observations",
            "Mean",
            "Median",
            "Sample_Std_Dev",
            "Minimum",
            "Maximum",
            "Skewness",
            "Excess_Kurtosis"

        ]].round(3)
    )


    print("\nQUARTER-OVER-QUARTER GROWTH STATISTICS")

    display(

        descriptive_stats_df[
            descriptive_stats_df["Metric"]
            .eq("QoQ_Growth_Pct")
        ][[

            "Ticker",
            "Observations",
            "Mean",
            "Median",
            "Sample_Std_Dev",
            "Minimum",
            "Maximum",
            "IQR"

        ]].round(3)
    )


    print("\nPROFITABILITY DISTRIBUTION STATISTICS")

    display(

        descriptive_stats_df[
            descriptive_stats_df["Metric"].isin([

                "Gross_Margin_Pct",

                "Operating_Margin_Pct",

                "Net_Margin_Pct",

                "FCF_Margin_Pct"
            ])
        ][[

            "Ticker",
            "Metric",
            "Observations",
            "Mean",
            "Median",
            "Sample_Std_Dev",
            "Skewness",
            "Excess_Kurtosis"

        ]].round(3)
    )


    print("\nCOMPLETE STATISTICAL SUMMARY")

    display(descriptive_stats_df.round(3))


    # STEP 9: Verify original dataset preservation

    assert revenue_growth_v2_df.equals(
        growth_backup_9a_df
    )

    assert financial_kpi_v2_df.equals(
        kpi_backup_9a_df
    )

    print("\nStatistical mathematical validation: PASS")

    print("Original dataset preservation: PASS")

    print("PHASE 9A: COMPLETE")


    # Original notebook cell 42
    # PHASE 9B: STATISTICAL DISTRIBUTION VISUALIZATION

    # STEP 1: Define visualization settings

    company_names = {

        "AMAT": "Applied Materials",

        "KLAC": "KLA Corporation",

        "LRCX": "Lam Research"
    }


    # STEP 2: Establish common histogram bin boundaries

    all_growth = statistical_base_df[
        "YoY_Growth_Pct"
    ].dropna()

    assert len(all_growth) > 0

    common_bins = np.histogram_bin_edges(

        all_growth,

        bins=10
    )


    # STEP 3: Plot individual company distributions

    for ticker, group in statistical_base_df.groupby(
        "Ticker"
    ):

        growth = group["YoY_Growth_Pct"].dropna()

        mean = growth.mean()

        median = growth.median()

        plt.figure(figsize=(10, 5))

        plt.hist(

            growth,

            bins=common_bins,

            edgecolor="black",

            alpha=0.75
        )

        plt.axvline(

            mean,

            linestyle="--",

            linewidth=2,

            label=f"Mean: {mean:.2f}%"
        )

        plt.axvline(

            median,

            linestyle=":",

            linewidth=2,

            label=f"Median: {median:.2f}%"
        )

        plt.title(

            f"{company_names[ticker]} - "
            "YoY Revenue Growth Distribution"
        )

        plt.xlabel("Year-over-Year Revenue Growth (%)")

        plt.ylabel("Number of Quarters")

        plt.legend()

        plt.grid(axis="y", alpha=0.25)

        plt.tight_layout()

        plt.close()


    # STEP 4: Comparative box plot

    company_order = ["AMAT", "KLAC", "LRCX"]

    growth_distributions = [

        statistical_base_df.loc[

            statistical_base_df["Ticker"].eq(ticker),

            "YoY_Growth_Pct"

        ].dropna().values

        for ticker in company_order
    ]

    plt.figure(figsize=(10, 6))

    plt.boxplot(

        growth_distributions,

        showmeans=True,

        whis=1.5
    )

    plt.xticks(

        [1, 2, 3],

        company_order
    )

    plt.axhline(

        0,

        linestyle="--",

        alpha=0.6
    )

    plt.title(
        "Semiconductor Peer Revenue Growth Distributions"
    )

    plt.ylabel("Year-over-Year Revenue Growth (%)")

    plt.grid(axis="y", alpha=0.25)

    plt.tight_layout()

    plt.close()


    # STEP 5: Comparative growth volatility table

    growth_volatility_df = (

        descriptive_stats_df[

            descriptive_stats_df["Metric"]
            .eq("YoY_Growth_Pct")
        ][[

            "Ticker",

            "Observations",

            "Mean",

            "Median",

            "Sample_Std_Dev",

            "IQR",

            "Skewness",

            "Excess_Kurtosis"
        ]]

        .sort_values("Sample_Std_Dev")
        .reset_index(drop=True)
    )

    growth_volatility_df["Volatility_Rank"] = (

        growth_volatility_df["Sample_Std_Dev"]

        .rank(method="dense", ascending=True)

        .astype(int)
    )

    print("COMPARATIVE REVENUE GROWTH VOLATILITY")

    display(growth_volatility_df.round(3))

    print("\nPHASE 9B: COMPLETE")


    # Original notebook cell 43
    # PHASE 9C: ADVANCED ROLLING TIME-SERIES STATISTICS

    rolling_analysis_df = statistical_base_df.copy(
        deep=True
    )

    rolling_analysis_df["Quarter_Index"] = (

        rolling_analysis_df["Fiscal_Year"] * 4

        + rolling_analysis_df["Fiscal_Quarter"]
    )


    # STEP 1: Verify chronological ordering

    rolling_analysis_df = (

        rolling_analysis_df

        .sort_values(["Ticker", "Quarter_Index"])

        .reset_index(drop=True)
    )

    for ticker, group in rolling_analysis_df.groupby(
        "Ticker"
    ):

        differences = group["Quarter_Index"].diff().dropna()

        assert differences.eq(1).all(), (
            f"Missing fiscal-quarter boundary: {ticker}"
        )


    # STEP 2: Define historical rolling windows

    rolling_windows = [4, 8]


    # STEP 3: Calculate rolling statistics

    for window in rolling_windows:

        grouped_growth = rolling_analysis_df.groupby(
            "Ticker"
        )["YoY_Growth_Pct"]


        # Rolling average revenue growth

        rolling_analysis_df[
            f"Rolling_Mean_{window}Q"
        ] = grouped_growth.transform(

            lambda x: x.rolling(

                window=window,

                min_periods=window

            ).mean()
        )


        # Rolling revenue growth volatility

        rolling_analysis_df[
            f"Rolling_Volatility_{window}Q"
        ] = grouped_growth.transform(

            lambda x: x.rolling(

                window=window,

                min_periods=window

            ).std(ddof=1)
        )


    # STEP 4: Calculate historical growth baselines
    # Exclude current observation to prevent self-inclusion

    rolling_analysis_df["Prior_8Q_Mean"] = (

        rolling_analysis_df.groupby(
            "Ticker"
        )["YoY_Growth_Pct"]

        .transform(

            lambda x: x.shift(1).rolling(

                window=8,

                min_periods=8

            ).mean()
        )
    )

    rolling_analysis_df["Prior_8Q_Std_Dev"] = (

        rolling_analysis_df.groupby(
            "Ticker"
        )["YoY_Growth_Pct"]

        .transform(

            lambda x: x.shift(1).rolling(

                window=8,

                min_periods=8

            ).std(ddof=1)
        )
    )


    # STEP 5: Measure deviation from recent historical mean

    rolling_analysis_df["Growth_Deviation_Pp"] = (

        rolling_analysis_df["YoY_Growth_Pct"]

        - rolling_analysis_df["Prior_8Q_Mean"]
    )


    # STEP 6: Calculate historical standardized surprise

    valid_surprise = (

        rolling_analysis_df["Prior_8Q_Std_Dev"].gt(0)

        & rolling_analysis_df[
            "Growth_Deviation_Pp"
        ].notna()
    )

    rolling_analysis_df["Rolling_Z_Score_8Q"] = np.nan

    rolling_analysis_df.loc[

        valid_surprise,

        "Rolling_Z_Score_8Q"

    ] = (

        rolling_analysis_df.loc[
            valid_surprise,
            "Growth_Deviation_Pp"
        ]

        / rolling_analysis_df.loc[
            valid_surprise,
            "Prior_8Q_Std_Dev"
        ]
    )


    # STEP 7: Display latest rolling financial statistics

    latest_rolling_df = (

        rolling_analysis_df.groupby("Ticker")

        .tail(1)
    )

    print("ROLLING REVENUE GROWTH ANALYSIS")
    print("=" * 60)

    display(

        latest_rolling_df[[

            "Ticker",

            "Quarter_End",

            "YoY_Growth_Pct",

            "Rolling_Mean_4Q",

            "Rolling_Mean_8Q",

            "Rolling_Volatility_4Q",

            "Rolling_Volatility_8Q",

            "Prior_8Q_Mean",

            "Growth_Deviation_Pp",

            "Rolling_Z_Score_8Q"

        ]].round(3)
    )


    # STEP 8: Comparative historical volatility chart

    plt.figure(figsize=(13, 6))

    for ticker, group in rolling_analysis_df.groupby(
        "Ticker"
    ):

        plt.plot(

            group["Quarter_End"],

            group["Rolling_Volatility_8Q"],

            linewidth=2,

            label=company_names[ticker]
        )

    plt.title(
        "Eight-Quarter Rolling Revenue Growth Volatility"
    )

    plt.ylabel("Standard Deviation (Percentage Points)")

    plt.xlabel("Quarter End")

    plt.legend()

    plt.grid(alpha=0.25)

    plt.tight_layout()

    plt.close()


    # STEP 9: Mathematical quality assurance

    volatility_columns = [

        "Rolling_Volatility_4Q",

        "Rolling_Volatility_8Q",

        "Prior_8Q_Std_Dev"
    ]

    for column in volatility_columns:

        assert rolling_analysis_df[
            column
        ].dropna().ge(0).all()

    assert len(rolling_analysis_df) == 105


    print("\nROLLING STATISTICAL COVERAGE")

    display(

        rolling_analysis_df.groupby("Ticker")[[

            "Rolling_Mean_4Q",

            "Rolling_Mean_8Q",

            "Rolling_Volatility_4Q",

            "Rolling_Volatility_8Q",

            "Rolling_Z_Score_8Q"

        ]].count()
    )

    print("\nFiscal-quarter continuity: PASS")

    print("Rolling statistical validation: PASS")

    print("PHASE 9C: COMPLETE")


    # Original notebook cell 44
    # PHASE 9D: ROBUST MULTIMETRIC STATISTICAL ANOMALY DETECTION

    anomaly_source_df = rolling_analysis_df.copy(deep=True)

    BASELINE_WINDOW = 8

    STANDARD_Z_THRESHOLD = 3.0

    MODIFIED_Z_THRESHOLD = 3.5

    IQR_MULTIPLIER = 1.5


    # STEP 1: Define financial monitoring variables

    anomaly_metrics = [

        "QoQ_Growth_Pct",

        "YoY_Growth_Pct",

        "Gross_Margin_Pct",

        "Operating_Margin_Pct",

        "Net_Margin_Pct",

        "FCF_Margin_Pct",

        "R_and_D_Intensity_Pct"
    ]


    # STEP 2: Reusable median absolute deviation function



    # STEP 3: Build reusable anomaly detection function

    def detect_financial_anomalies(group, metric):

        result = group[[

            "Ticker",

            "Fiscal_Year",

            "Fiscal_Quarter",

            "Calendar_Quarter",

            "Quarter_End"

        ]].copy()

        result["Metric"] = metric

        current = pd.to_numeric(
            group[metric],
            errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

        result["Current_Value"] = current


        # Exclude current quarter from baseline

        prior = current.shift(1)

        historical = prior.rolling(

            window=BASELINE_WINDOW,

            min_periods=BASELINE_WINDOW
        )


        # STEP 4: Calculate historical baseline statistics

        result["Historical_Mean"] = historical.mean()

        result["Historical_Median"] = historical.median()

        result["Historical_Std_Dev"] = historical.std(ddof=1)

        result["Historical_MAD"] = historical.apply(

            calculate_mad,

            raw=True
        )

        result["Historical_Q1"] = historical.quantile(0.25)

        result["Historical_Q3"] = historical.quantile(0.75)

        result["Historical_IQR"] = (

            result["Historical_Q3"]

            - result["Historical_Q1"]
        )


        # STEP 5: Calculate standard Z-score

        standard_denominator = (

            result["Historical_Std_Dev"].where(

                result["Historical_Std_Dev"].gt(0)
            )
        )

        result["Standard_Z_Score"] = (

            current - result["Historical_Mean"]

        ) / standard_denominator


        # STEP 6: Calculate robust modified Z-score

        mad_denominator = (

            result["Historical_MAD"].where(

                result["Historical_MAD"].gt(0)
            )
        )

        result["Modified_Z_Score"] = (

            0.67448975

            * (current - result["Historical_Median"])

            / mad_denominator
        )


        # STEP 7: Calculate IQR anomaly boundaries

        result["IQR_Lower_Bound"] = (

            result["Historical_Q1"]

            - IQR_MULTIPLIER * result["Historical_IQR"]
        )

        result["IQR_Upper_Bound"] = (

            result["Historical_Q3"]

            + IQR_MULTIPLIER * result["Historical_IQR"]
        )


        # STEP 8: Generate nullable anomaly indicators

        result["Standard_Z_Flag"] = (

            result["Standard_Z_Score"]

            .abs()

            .ge(STANDARD_Z_THRESHOLD)

            .astype("boolean")

            .where(result["Standard_Z_Score"].notna())
        )

        result["Modified_Z_Flag"] = (

            result["Modified_Z_Score"]

            .abs()

            .ge(MODIFIED_Z_THRESHOLD)

            .astype("boolean")

            .where(result["Modified_Z_Score"].notna())
        )

        valid_iqr = (

            current.notna()

            & result["Historical_IQR"].gt(0)
        )

        result["IQR_Flag"] = (

            (

                current.lt(result["IQR_Lower_Bound"])

                | current.gt(result["IQR_Upper_Bound"])
            )

            .astype("boolean")

            .where(valid_iqr)
        )


        # STEP 9: Combine anomaly detection signals

        flag_columns = [

            "Standard_Z_Flag",

            "Modified_Z_Flag",

            "IQR_Flag"
        ]

        result["Methods_Available"] = (

            result[flag_columns].notna().sum(axis=1)
        )

        result["Anomaly_Score"] = (

            result[flag_columns]

            .astype("Float64")

            .sum(axis=1, min_count=3)
        )


        # STEP 10: Classify financial exceptions

        severity_mapping = {

            0: "NORMAL",

            1: "WATCH",

            2: "ELEVATED",

            3: "HIGH_PRIORITY"
        }

        result["Alert_Severity"] = (

            result["Anomaly_Score"]

            .map(severity_mapping)

            .fillna("INSUFFICIENT_BASELINE")
        )


        # STEP 11: Determine direction of deviation

        result["Deviation_Pp"] = (

            current - result["Historical_Median"]
        )

        result["Deviation_Direction"] = np.select(

            [

                result["Deviation_Pp"].gt(0),

                result["Deviation_Pp"].lt(0),

                result["Deviation_Pp"].eq(0)
            ],

            [

                "ABOVE_BASELINE",

                "BELOW_BASELINE",

                "AT_BASELINE"
            ],

            default="UNAVAILABLE"
        )

        return result


    # STEP 12: Execute anomaly engine across all companies

    anomaly_results = []

    for ticker, group in anomaly_source_df.groupby("Ticker"):

        group = group.sort_values("Quarter_Index")

        for metric in anomaly_metrics:

            anomaly_results.append(

                detect_financial_anomalies(
                    group,
                    metric
                )
            )


    anomaly_engine_df = pd.concat(

        anomaly_results,

        ignore_index=True
    )


    # STEP 13: Validate analytical structure

    assert len(anomaly_engine_df) == 105 * len(anomaly_metrics)

    assert not anomaly_engine_df.duplicated([

        "Ticker",

        "Fiscal_Year",

        "Fiscal_Quarter",

        "Metric"

    ]).any()

    assert anomaly_engine_df[

        "Anomaly_Score"

    ].dropna().between(0, 3).all()


    # STEP 14: Reconcile standard Z-score with Phase 9C

    z_score_comparison_df = (

        anomaly_engine_df[

            anomaly_engine_df["Metric"].eq("YoY_Growth_Pct")

        ].merge(

            rolling_analysis_df[[

                "Ticker",

                "Fiscal_Year",

                "Fiscal_Quarter",

                "Rolling_Z_Score_8Q"

            ]],

            on=[

                "Ticker",

                "Fiscal_Year",

                "Fiscal_Quarter"

            ],

            validate="one_to_one"
        )
    )

    np.testing.assert_allclose(

        z_score_comparison_df["Standard_Z_Score"],

        z_score_comparison_df["Rolling_Z_Score_8Q"],

        rtol=1e-10,

        atol=1e-10,

        equal_nan=True
    )


    # STEP 15: Generate consolidated exception report

    financial_alerts_df = anomaly_engine_df[

        anomaly_engine_df["Alert_Severity"].isin([

            "WATCH",

            "ELEVATED",

            "HIGH_PRIORITY"
        ])

    ].copy()

    financial_alerts_df = financial_alerts_df.sort_values(

        ["Quarter_End", "Anomaly_Score"],

        ascending=[False, False]
    )


    # STEP 16: Latest company revenue growth alerts

    latest_growth_alerts_df = (

        anomaly_engine_df[

            anomaly_engine_df["Metric"].eq("YoY_Growth_Pct")

        ]

        .sort_values("Quarter_End")

        .groupby("Ticker")

        .tail(1)
    )


    print("ADVANCED FINANCIAL ANOMALY DETECTION ENGINE")
    print("=" * 60)

    print("Total company-quarter-metric evaluations:",
          len(anomaly_engine_df))

    print("Financial monitoring variables:",
          len(anomaly_metrics))

    print("Total classified alerts:",
          len(financial_alerts_df))


    print("\nALERT CLASSIFICATION BY COMPANY")

    display(pd.crosstab(

        anomaly_engine_df["Ticker"],

        anomaly_engine_df["Alert_Severity"]
    ))


    print("\nLATEST YOY REVENUE GROWTH ALERTS")

    display(latest_growth_alerts_df[[

        "Ticker",

        "Quarter_End",

        "Current_Value",

        "Historical_Mean",

        "Historical_Median",

        "Standard_Z_Score",

        "Modified_Z_Score",

        "IQR_Flag",

        "Anomaly_Score",

        "Alert_Severity"

    ]].round(3))


    print("\nLATEST 15 FINANCIAL EXCEPTIONS")

    display(financial_alerts_df[[

        "Ticker",

        "Quarter_End",

        "Metric",

        "Current_Value",

        "Standard_Z_Score",

        "Modified_Z_Score",

        "Anomaly_Score",

        "Alert_Severity",

        "Deviation_Direction"

    ]].head(15).round(3))


    # STEP 17: Confirm source preservation

    assert rolling_analysis_df.equals(
        anomaly_source_df
    )

    print("\nRecord uniqueness: PASS")

    print("Standard Z-score reconciliation: PASS")

    print("Source dataset preservation: PASS")

    print("PHASE 9D: COMPLETE")


    # Original notebook cell 45
    # PHASE 9E: VISUAL FINANCIAL EXCEPTION MONITORING

    for ticker in ["LRCX", "AMAT", "KLAC"]:

        chart_data = anomaly_engine_df[

            anomaly_engine_df["Ticker"].eq(ticker)

            & anomaly_engine_df["Metric"].eq(
                "YoY_Growth_Pct"
            )

        ].sort_values("Quarter_End").copy()


        dates = pd.to_datetime(
            chart_data["Quarter_End"]
        )


        # Identify elevated and high-priority alerts

        elevated = chart_data["Alert_Severity"].eq(
            "ELEVATED"
        )

        high_priority = chart_data["Alert_Severity"].eq(
            "HIGH_PRIORITY"
        )


        plt.figure(figsize=(14, 6))


        # Actual revenue growth

        plt.plot(

            dates,

            chart_data["Current_Value"],

            linewidth=2,

            label="Actual YoY growth"
        )


        # Historical baseline

        plt.plot(

            dates,

            chart_data["Historical_Median"],

            linestyle="--",

            linewidth=1.8,

            label="Prior 8Q median"
        )


        # Historical IQR boundaries

        plt.fill_between(

            dates,

            chart_data["IQR_Lower_Bound"].to_numpy(dtype=float),

            chart_data["IQR_Upper_Bound"].to_numpy(dtype=float),

            alpha=0.15,

            label="Historical IQR detection range"
        )


        # Elevated financial alerts

        plt.scatter(

            dates[elevated],

            chart_data.loc[elevated, "Current_Value"],

            s=90,

            marker="D",

            label="Elevated alert",

            zorder=5
        )


        # High-priority financial alerts

        plt.scatter(

            dates[high_priority],

            chart_data.loc[high_priority, "Current_Value"],

            s=150,

            marker="X",

            label="High-priority alert",

            zorder=6
        )


        plt.axhline(

            0,

            linestyle=":",

            alpha=0.6
        )

        plt.title(

            f"{company_names[ticker]} - "
            "Statistical Revenue Growth Monitoring"
        )

        plt.xlabel("Quarter End")

        plt.ylabel("YoY Revenue Growth (%)")

        plt.legend()

        plt.grid(alpha=0.25)

        plt.tight_layout()

        plt.close()


    print("PHASE 9E: COMPLETE")


    # Original notebook cell 46
    # PHASE 10A: ADVANCED COMPETITIVE CORRELATION ANALYSIS

    from itertools import combinations

    correlation_metrics = [

        "QoQ_Growth_Pct",

        "YoY_Growth_Pct",

        "Gross_Margin_Pct",

        "Net_Margin_Pct",

        "FCF_Margin_Pct"
    ]

    company_order = ["AMAT", "KLAC", "LRCX"]

    correlation_results = []

    correlation_matrices = {}


    # STEP 1: Verify calendar-quarter uniqueness

    assert not statistical_base_df.duplicated([

        "Ticker",

        "Calendar_Quarter"

    ]).any()


    # STEP 2: Construct aligned company time series

    for metric in correlation_metrics:

        aligned = (

            statistical_base_df.pivot(

                index="Calendar_Quarter",

                columns="Ticker",

                values=metric

            )

            .reindex(columns=company_order)

            .sort_index()
        )


        # Require a common sample across all three peers

        complete = aligned.dropna(how="any")

        n = len(complete)

        if n < 8:

            print(
                f"Insufficient common observations: {metric}"
            )

            continue


        # STEP 3: Calculate Pearson correlation matrix

        pearson_matrix = complete.corr(
            method="pearson"
        )


        # STEP 4: Calculate Spearman correlation matrix

        spearman_matrix = complete.corr(
            method="spearman"
        )


        correlation_matrices[metric] = {

            "Pearson": pearson_matrix,

            "Spearman": spearman_matrix,

            "Observations": n
        }


        # STEP 5: Calculate pair-specific relationships

        for company_a, company_b in combinations(

            company_order,

            2
        ):

            pearson_r = pearson_matrix.loc[
                company_a, company_b
            ]

            spearman_r = spearman_matrix.loc[
                company_a, company_b
            ]


            # Sensitivity analysis:
            # exclude latest common calendar quarter

            reduced_sample = complete.iloc[:-1]

            pearson_without_latest = (

                reduced_sample[company_a].corr(

                    reduced_sample[company_b],

                    method="pearson"
                )
            )

            correlation_results.append({

                "Metric": metric,

                "Company_A": company_a,

                "Company_B": company_b,

                "Common_Observations": n,

                "First_Quarter": complete.index.min(),

                "Last_Quarter": complete.index.max(),

                "Pearson_R": pearson_r,

                "Spearman_R": spearman_r,

                "Pearson_Without_Latest":
                    pearson_without_latest,

                "Latest_Observation_Impact":

                    pearson_r - pearson_without_latest
            })


    correlation_engine_df = pd.DataFrame(

        correlation_results
    )


    # STEP 6: Mathematical quality assurance

    assert not correlation_engine_df.empty

    for column in ["Pearson_R", "Spearman_R"]:

        assert correlation_engine_df[

            column

        ].dropna().abs().le(1 + 1e-10).all()


    for metric, matrices in correlation_matrices.items():

        for method in ["Pearson", "Spearman"]:

            matrix = matrices[method].to_numpy()

            np.testing.assert_allclose(

                matrix,

                matrix.T,

                equal_nan=True
            )

            diagonal = np.diag(matrix)

            assert np.allclose(

                diagonal[np.isfinite(diagonal)],

                1
            )


    # STEP 7: Display competitive relationships

    print("SEMICONDUCTOR COMPETITIVE CORRELATION ENGINE")
    print("=" * 60)

    print("Financial variables analyzed:",
          len(correlation_matrices))

    print("Company-pair relationships:",
          len(correlation_engine_df))


    print("\nYOY REVENUE GROWTH CORRELATIONS")

    display(

        correlation_engine_df[

            correlation_engine_df["Metric"]
            .eq("YoY_Growth_Pct")

        ].round(3)
    )


    print("\nQOQ REVENUE GROWTH CORRELATIONS")

    display(

        correlation_engine_df[

            correlation_engine_df["Metric"]
            .eq("QoQ_Growth_Pct")

        ].round(3)
    )


    print("\nPEARSON CORRELATION MATRIX - YOY GROWTH")

    display(

        correlation_matrices["YoY_Growth_Pct"][
            "Pearson"
        ].round(3)
    )


    print("\nSPEARMAN CORRELATION MATRIX - YOY GROWTH")

    display(

        correlation_matrices["YoY_Growth_Pct"][
            "Spearman"
        ].round(3)
    )


    print("\nCOMPLETE COMPETITIVE CORRELATION REPORT")

    display(correlation_engine_df.round(3))


    # STEP 8: Visualize actual correlation matrices

    for method in ["Pearson", "Spearman"]:

        matrix = correlation_matrices[

            "YoY_Growth_Pct"

        ][method]

        fig, ax = plt.subplots(figsize=(7, 6))

        heatmap = ax.imshow(

            matrix.to_numpy(),

            cmap="coolwarm",

            vmin=-1,

            vmax=1
        )

        ax.set_xticks(range(len(company_order)))

        ax.set_yticks(range(len(company_order)))

        ax.set_xticklabels(company_order)

        ax.set_yticklabels(company_order)

        for i in range(len(company_order)):

            for j in range(len(company_order)):

                ax.text(

                    j,

                    i,

                    f"{matrix.iloc[i, j]:.3f}",

                    ha="center",

                    va="center"
                )

        ax.set_title(

            f"{method} Correlation - YoY Revenue Growth"
        )

        fig.colorbar(

            heatmap,

            ax=ax,

            label="Correlation coefficient"
        )

        plt.tight_layout()

        plt.close()


    print("\nCorrelation coefficient validation: PASS")

    print("Correlation matrix symmetry: PASS")

    print("PHASE 10A: COMPLETE")


    # Original notebook cell 47
    # PHASE 10B: AUTOCORRELATION AND DYNAMIC PEER RELATIONSHIPS

    from itertools import combinations

    time_series_source_df = statistical_base_df.copy(deep=True)

    autocorrelation_records = []

    time_series_metrics = [

        "QoQ_Growth_Pct",

        "YoY_Growth_Pct"
    ]


    # STEP 1: Calculate lagged autocorrelation

    for ticker, group in time_series_source_df.groupby("Ticker"):

        group = group.sort_values(
            ["Fiscal_Year", "Fiscal_Quarter"]
        ).copy()

        quarter_index = (

            group["Fiscal_Year"] * 4

            + group["Fiscal_Quarter"]
        )

        assert quarter_index.diff().dropna().eq(1).all()

        for metric in time_series_metrics:

            series = group[metric]

            for lag in range(1, 5):

                paired = pd.DataFrame({

                    "Current": series,

                    "Lagged": series.shift(lag)

                }).dropna()

                n = len(paired)

                correlation = (

                    paired["Current"].corr(
                        paired["Lagged"]
                    )

                    if n >= 8 else np.nan
                )

                autocorrelation_records.append({

                    "Ticker": ticker,

                    "Metric": metric,

                    "Lag_Quarters": lag,

                    "Paired_Observations": n,

                    "Autocorrelation": correlation
                })


    autocorrelation_df = pd.DataFrame(
        autocorrelation_records
    )

    assert len(autocorrelation_df) == 24

    assert autocorrelation_df[
        "Autocorrelation"
    ].dropna().abs().le(1 + 1e-10).all()


    print("ADVANCED AUTOCORRELATION ANALYSIS")
    print("=" * 60)

    print("\nYOY REVENUE GROWTH AUTOCORRELATION")

    display(

        autocorrelation_df[

            autocorrelation_df["Metric"]
            .eq("YoY_Growth_Pct")

        ].pivot(

            index="Ticker",

            columns="Lag_Quarters",

            values="Autocorrelation"

        ).round(3)
    )


    print("\nQOQ REVENUE GROWTH AUTOCORRELATION")

    display(

        autocorrelation_df[

            autocorrelation_df["Metric"]
            .eq("QoQ_Growth_Pct")

        ].pivot(

            index="Ticker",

            columns="Lag_Quarters",

            values="Autocorrelation"

        ).round(3)
    )


    # STEP 2: Align peer revenue growth by calendar quarter

    aligned_peer_growth_df = (

        time_series_source_df.pivot(

            index="Calendar_Quarter",

            columns="Ticker",

            values="YoY_Growth_Pct"
        )
    )


    # Convert to a genuine quarterly time index

    aligned_peer_growth_df.index = pd.PeriodIndex(

        aligned_peer_growth_df.index,

        freq="Q"
    )

    aligned_peer_growth_df = aligned_peer_growth_df.sort_index()


    # Preserve missing quarters rather than compressing time

    complete_quarter_index = pd.period_range(

        aligned_peer_growth_df.index.min(),

        aligned_peer_growth_df.index.max(),

        freq="Q"
    )

    aligned_peer_growth_df = (

        aligned_peer_growth_df.reindex(
            complete_quarter_index
        )
    )


    # STEP 3: Calculate rolling peer correlations

    rolling_peer_records = []

    for company_a, company_b in combinations(

        ["AMAT", "KLAC", "LRCX"],

        2
    ):

        for window in [8, 12]:

            rolling_correlation = (

                aligned_peer_growth_df[company_a]

                .rolling(

                    window=window,

                    min_periods=window

                ).corr(

                    aligned_peer_growth_df[company_b]
                )
            )

            for quarter, value in rolling_correlation.items():

                rolling_peer_records.append({

                    "Calendar_Quarter": str(quarter),

                    "Company_A": company_a,

                    "Company_B": company_b,

                    "Window_Quarters": window,

                    "Rolling_Correlation": value
                })


    rolling_peer_correlation_df = pd.DataFrame(

        rolling_peer_records
    )


    # STEP 4: Mathematical validation

    assert rolling_peer_correlation_df[

        "Rolling_Correlation"

    ].dropna().abs().le(1 + 1e-10).all()

    assert not rolling_peer_correlation_df.duplicated([

        "Calendar_Quarter",

        "Company_A",

        "Company_B",

        "Window_Quarters"

    ]).any()


    # STEP 5: Latest dynamic competitive relationships

    latest_rolling_peer_df = (

        rolling_peer_correlation_df

        .sort_values("Calendar_Quarter")

        .groupby([

            "Company_A",

            "Company_B",

            "Window_Quarters"

        ]).tail(1)
    )

    print("\nLATEST ROLLING PEER CORRELATIONS")

    display(latest_rolling_peer_df.round(3))


    # STEP 6: Visualize twelve-quarter correlations

    plt.figure(figsize=(13, 6))

    plot_data = rolling_peer_correlation_df[

        rolling_peer_correlation_df["Window_Quarters"].eq(12)
    ]

    for (a, b), group in plot_data.groupby(

        ["Company_A", "Company_B"]
    ):

        dates = pd.PeriodIndex(

            group["Calendar_Quarter"],

            freq="Q"

        ).to_timestamp(how="end")

        plt.plot(

            dates,

            group["Rolling_Correlation"],

            linewidth=2,

            label=f"{a} - {b}"
        )

    plt.axhline(0, linestyle="--", alpha=0.6)

    plt.ylim(-1.05, 1.05)

    plt.title(
        "Dynamic Semiconductor Revenue Growth Correlations"
    )

    plt.xlabel("Calendar Quarter")

    plt.ylabel("12-Quarter Pearson Correlation")

    plt.legend()

    plt.grid(alpha=0.25)

    plt.tight_layout()

    plt.close()


    # STEP 7: Protect original data

    assert statistical_base_df.equals(
        time_series_source_df
    )

    print("\nAutocorrelation validation: PASS")

    print("Rolling correlation validation: PASS")

    print("Original dataset preservation: PASS")

    print("PHASE 10B: COMPLETE")

    return {'anomaly_engine_df': anomaly_engine_df, 'autocorrelation_df': autocorrelation_df, 'company_names': company_names, 'correlation_engine_df': correlation_engine_df, 'descriptive_stats_df': descriptive_stats_df, 'financial_alerts_df': financial_alerts_df, 'pd': pd, 'plt': plt, 'rolling_analysis_df': rolling_analysis_df, 'rolling_peer_correlation_df': rolling_peer_correlation_df, 'statistical_base_df': statistical_base_df}
