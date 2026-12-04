"""Reproducible snapshot stage, adapted from original notebook cells 51, 52, 53."""
from .common import display

import pandas as pd
import numpy as np

def normalize_column_name(column):

    return str(column).replace(
        "\ufeff", ""
    ).strip().upper()


def load_fred_series_v2(
    file,
    series_id,
    output_name
):

    raw = pd.read_csv(file)

    raw.columns = [

        normalize_column_name(column)

        for column in raw.columns
    ]

    date_candidates = [

        column for column in raw.columns

        if column in [
            "DATE",
            "OBSERVATION_DATE"
        ]
    ]

    assert len(date_candidates) == 1, (
        f"Date column not identified in {file.name}"
    )

    assert series_id in raw.columns

    result = raw[[
        date_candidates[0],
        series_id
    ]].copy()

    result.columns = [
        "Date",
        output_name
    ]

    result["Date"] = pd.to_datetime(

        result["Date"],

        errors="raise"
    )

    result[output_name] = pd.to_numeric(

        result[output_name],

        errors="coerce"
    ).replace(
        [np.inf, -np.inf],
        np.nan
    )

    result["Month"] = (
        result["Date"].dt.to_period("M")
    )

    assert result["Date"].notna().all()

    assert result[output_name].notna().any()

    assert not result["Month"].duplicated().any(), (
        f"Duplicate monthly records in {file.name}"
    )

    return result[[
        "Month",
        output_name
    ]].sort_values("Month")



def run(company_names, plt, source_dir, statistical_base_df):
    # Original notebook cell 51
    # PHASE 10C-R: CORRECTED ECONOMIC DATA INTEGRATION

    import pandas as pd
    import numpy as np
    from pathlib import Path
    import hashlib


    # STEP 1: Preserve existing financial data

    financial_backup_10cr_df = statistical_base_df.copy(
        deep=True
    )

    assert len(financial_backup_10cr_df) == 105


    # STEP 2: Define economic series mapping

    economic_series_v2 = {

        "IPG3344S": "Industrial_Production_Index",

        "CAPUTLG3344S": "Capacity_Utilization_Pct"
    }


    # STEP 3: Discover uploaded CSV files

    available_csv_v2 = [

        file

        for file in source_dir.iterdir()

        if file.is_file()
        and file.suffix.lower() == ".csv"
    ]




    economic_file_map_v2 = {}

    print("ECONOMIC FILE DISCOVERY")
    print("=" * 60)

    for series_id in economic_series_v2:

        matching_files = []

        for file in available_csv_v2:

            try:

                headers = pd.read_csv(
                    file,
                    nrows=0
                ).columns

                normalized_headers = [

                    normalize_column_name(column)

                    for column in headers
                ]

                if series_id in normalized_headers:

                    matching_files.append(file)

            except Exception as error:

                print(
                    "Skipped file:",
                    file.name,
                    "| Reason:",
                    error
                )


        if len(matching_files) != 1:

            raise ValueError(

                f"Expected one CSV containing {series_id}; "
                f"found {matching_files}. "
                "Upload the missing CSV or resolve duplicate files."
            )


        economic_file_map_v2[series_id] = matching_files[0]

        print(
            series_id,
            "->",
            matching_files[0].name
        )


    # STEP 4: Create reusable economic data loader



    # STEP 5: Load both economic datasets

    economic_monthly_series_v2 = {}

    economic_audit_records_v2 = []

    for series_id, output_name in economic_series_v2.items():

        file = economic_file_map_v2[series_id]

        data = load_fred_series_v2(

            file,

            series_id,

            output_name
        )

        economic_monthly_series_v2[series_id] = data

        valid_data = data.dropna(
            subset=[output_name]
        )

        economic_audit_records_v2.append({

            "FRED_Series": series_id,

            "File": file.name,

            "Raw_Observations": len(data),

            "Valid_Observations": len(valid_data),

            "Missing_Observations": (
                len(data) - len(valid_data)
            ),

            "First_Valid_Month": str(
                valid_data["Month"].min()
            ),

            "Last_Valid_Month": str(
                valid_data["Month"].max()
            ),

            "SHA256": hashlib.sha256(
                file.read_bytes()
            ).hexdigest()
        })


    economic_source_audit_v2_df = pd.DataFrame(

        economic_audit_records_v2
    )


    # STEP 6: Merge both monthly economic series

    economic_monthly_v2_df = (

        economic_monthly_series_v2["IPG3344S"]

        .merge(

            economic_monthly_series_v2["CAPUTLG3344S"],

            on="Month",

            how="outer",

            validate="one_to_one"
        )

        .sort_values("Month")
    )


    # STEP 7: Establish historical research window

    economic_month_index_v2 = pd.period_range(

        start="2016-01",

        end="2026-09",

        freq="M"
    )


    economic_monthly_v2_df = (

        economic_monthly_v2_df

        .set_index("Month")

        .reindex(economic_month_index_v2)

        .rename_axis("Month")

        .reset_index()
    )


    # STEP 8: Validate economic data

    assert economic_monthly_v2_df[

        "Industrial_Production_Index"

    ].dropna().gt(0).all()


    assert economic_monthly_v2_df[

        "Capacity_Utilization_Pct"

    ].dropna().ge(0).all()


    # STEP 9: Construct calendar-quarter identifiers

    economic_monthly_v2_df["Calendar_Quarter"] = (

        economic_monthly_v2_df["Month"]

        .dt.asfreq("Q")
    )


    # STEP 10: Aggregate monthly observations into quarters

    economic_quarterly_v2_df = (

        economic_monthly_v2_df.groupby(

            "Calendar_Quarter"

        ).agg(

            Industrial_Production_Index=(

                "Industrial_Production_Index",

                "mean"
            ),

            Industrial_Production_Months=(

                "Industrial_Production_Index",

                "count"
            ),

            Capacity_Utilization_Pct=(

                "Capacity_Utilization_Pct",

                "mean"
            ),

            Capacity_Utilization_Months=(

                "Capacity_Utilization_Pct",

                "count"
            )
        )

        .sort_index()
    )


    # STEP 11: Reject incomplete quarterly observations

    economic_quarterly_v2_df.loc[

        economic_quarterly_v2_df[
            "Industrial_Production_Months"
        ].ne(3),

        "Industrial_Production_Index"

    ] = np.nan


    economic_quarterly_v2_df.loc[

        economic_quarterly_v2_df[
            "Capacity_Utilization_Months"
        ].ne(3),

        "Capacity_Utilization_Pct"

    ] = np.nan


    # STEP 12: Calculate industrial production growth

    economic_quarterly_v2_df["IP_YoY_Growth_Pct"] = (

        economic_quarterly_v2_df[
            "Industrial_Production_Index"
        ]

        .pct_change(
            periods=4,
            fill_method=None
        )

        * 100
    )


    economic_quarterly_v2_df["IP_QoQ_Growth_Pct"] = (

        economic_quarterly_v2_df[
            "Industrial_Production_Index"
        ]

        .pct_change(
            periods=1,
            fill_method=None
        )

        * 100
    )


    # STEP 13: Calculate capacity utilization changes

    economic_quarterly_v2_df[
        "Capacity_Utilization_YoY_Change_Pp"
    ] = (

        economic_quarterly_v2_df[
            "Capacity_Utilization_Pct"
        ].diff(4)
    )


    economic_quarterly_v2_df[
        "Capacity_Utilization_QoQ_Change_Pp"
    ] = (

        economic_quarterly_v2_df[
            "Capacity_Utilization_Pct"
        ].diff(1)
    )


    # STEP 14: Prepare economic data for integration

    economic_quarterly_v2_df = (

        economic_quarterly_v2_df.reset_index()
    )

    economic_quarterly_v2_df["Calendar_Quarter"] = (

        economic_quarterly_v2_df[
            "Calendar_Quarter"
        ].astype(str)
    )


    # STEP 15: Integrate financial and economic datasets

    economic_financial_v2_df = (

        financial_backup_10cr_df.merge(

            economic_quarterly_v2_df,

            on="Calendar_Quarter",

            how="left",

            validate="many_to_one"
        )
    )


    # STEP 16: Define research variables

    economic_variables_v2 = [

        "Industrial_Production_Index",

        "IP_YoY_Growth_Pct",

        "IP_QoQ_Growth_Pct",

        "Capacity_Utilization_Pct",

        "Capacity_Utilization_YoY_Change_Pp",

        "Capacity_Utilization_QoQ_Change_Pp"
    ]


    # STEP 17: Quality assurance controls

    assert len(economic_financial_v2_df) == 105

    assert not economic_financial_v2_df.duplicated([

        "Ticker",

        "Fiscal_Year",

        "Fiscal_Quarter"

    ]).any()


    assert economic_quarterly_v2_df[
        "Calendar_Quarter"
    ].is_unique


    for variable in economic_variables_v2:

        assert economic_financial_v2_df[
            variable
        ].notna().any(), (
            f"No usable economic observations: {variable}"
        )


    assert statistical_base_df.equals(

        financial_backup_10cr_df
    )


    # STEP 18: Generate economic data audit

    print("\nECONOMIC SOURCE AUDIT")
    print("=" * 60)

    display(

        economic_source_audit_v2_df.drop(

            columns="SHA256"
        )
    )


    print("\nLATEST EIGHT QUARTERS OF ECONOMIC DATA")

    display(

        economic_quarterly_v2_df.tail(8).round(3)
    )


    print("\nLATEST INTEGRATED COMPANY RESULTS")

    display(

        economic_financial_v2_df

        .sort_values("Quarter_End")

        .groupby("Ticker")

        .tail(1)[[

            "Ticker",

            "Quarter_End",

            "YoY_Growth_Pct",

            "Industrial_Production_Index",

            "IP_YoY_Growth_Pct",

            "Capacity_Utilization_Pct",

            "Capacity_Utilization_YoY_Change_Pp"

        ]].round(3)
    )


    print("\nECONOMIC DATA COVERAGE")

    display(

        economic_financial_v2_df.groupby("Ticker")[

            economic_variables_v2

        ].count()
    )


    print("\nINTEGRATION SUMMARY")
    print("=" * 60)

    print(
        "Monthly economic periods:",
        len(economic_monthly_v2_df)
    )

    print(
        "Quarterly economic periods:",
        len(economic_quarterly_v2_df)
    )

    print(
        "Company-quarter observations:",
        len(economic_financial_v2_df)
    )

    print(
        "Economic research variables:",
        len(economic_variables_v2)
    )

    print("\nEconomic file discovery: PASS")

    print("Economic data validation: PASS")

    print("Economic-financial integration: PASS")

    print("Company-quarter uniqueness: PASS")

    print("Original financial dataset preservation: PASS")

    print("\nPHASE 10C-R: COMPLETE")


    # Original notebook cell 52
    # PHASE 10D: ECONOMIC LEAD-LAG CORRELATION ENGINE

    from itertools import product

    # STEP 1: Protect existing economic-financial datasets

    economic_backup_10d_df = economic_financial_v2_df.copy(
        deep=True
    )

    quarterly_economic_backup_10d_df = (
        economic_quarterly_v2_df.copy(deep=True)
    )


    # STEP 2: Define research specifications

    research_specifications = {

        "YoY_Growth_Pct": [

            "IP_YoY_Growth_Pct",

            "Capacity_Utilization_YoY_Change_Pp",

            "Capacity_Utilization_Pct"
        ],

        "QoQ_Growth_Pct": [

            "IP_QoQ_Growth_Pct",

            "Capacity_Utilization_QoQ_Change_Pp",

            "Capacity_Utilization_Pct"
        ]
    }

    research_lags = list(range(-4, 5))

    research_companies = ["AMAT", "KLAC", "LRCX"]

    MINIMUM_OBSERVATIONS = 12


    # STEP 3: Establish complete economic time index

    economic_time_series_df = (
        quarterly_economic_backup_10d_df
        .set_index("Calendar_Quarter")
    )

    economic_time_series_df.index = pd.PeriodIndex(
        economic_time_series_df.index,
        freq="Q"
    )

    economic_time_series_df = (
        economic_time_series_df.sort_index()
    )

    economic_time_series_df = (
        economic_time_series_df.reindex(

            pd.period_range(

                economic_time_series_df.index.min(),

                economic_time_series_df.index.max(),

                freq="Q"
            )
        )
    )

    assert economic_time_series_df.index.is_unique


    # STEP 4: Validate lag direction using synthetic data

    test_series = pd.Series([10, 20, 30, 40])

    assert test_series.shift(1).iloc[2] == 20

    assert test_series.shift(-1).iloc[2] == 40


    # STEP 5: Reusable correlation function

    def calculate_safe_correlation(x, y, method):

        paired = pd.concat(
            [x, y],
            axis=1
        ).dropna()

        if len(paired) < MINIMUM_OBSERVATIONS:

            return np.nan

        if (
            paired.iloc[:, 0].nunique() < 2
            or paired.iloc[:, 1].nunique() < 2
        ):

            return np.nan

        return paired.iloc[:, 0].corr(

            paired.iloc[:, 1],

            method=method
        )


    # STEP 6: Generate lagged economic features

    economic_lag_records = []

    common_sample_records = []

    for target, indicators in research_specifications.items():

        # Align financial observations by calendar quarter

        financial_aligned = (
            economic_backup_10d_df.pivot(

                index="Calendar_Quarter",

                columns="Ticker",

                values=target
            )
        )

        financial_aligned.index = pd.PeriodIndex(

            financial_aligned.index,

            freq="Q"
        )

        financial_aligned = (
            financial_aligned.reindex(

                index=economic_time_series_df.index,

                columns=research_companies
            )
        )


        # Construct a separate lagged feature for each indicator

        lagged_features = {}

        for indicator, lag in product(

            indicators,

            research_lags
        ):

            feature_name = f"{indicator}_Lag_{lag}"

            lagged_features[feature_name] = (

                economic_time_series_df[indicator]

                .shift(lag)
            )


        lagged_features_df = pd.DataFrame(
            lagged_features
        )


        # STEP 7: Establish fixed common research sample

        research_panel = financial_aligned.join(

            lagged_features_df,

            how="left",

            validate="one_to_one"
        )

        common_sample = research_panel.dropna(
            how="any"
        )

        assert len(common_sample) >= (
            MINIMUM_OBSERVATIONS
        ), "Insufficient common historical observations."


        common_sample_records.append({

            "Target": target,

            "Common_Observations": len(common_sample),

            "First_Quarter": str(
                common_sample.index.min()
            ),

            "Last_Quarter": str(
                common_sample.index.max()
            )
        })


        # STEP 8: Evaluate each company and economic lag

        for ticker, indicator, lag in product(

            research_companies,

            indicators,

            research_lags
        ):

            feature_name = f"{indicator}_Lag_{lag}"

            x = common_sample[feature_name]

            y = common_sample[ticker]


            # Fixed-sample Pearson coefficient

            pearson_r = calculate_safe_correlation(

                x,

                y,

                method="pearson"
            )


            # Fixed-sample Spearman coefficient

            spearman_r = calculate_safe_correlation(

                x,

                y,

                method="spearman"
            )


            # All available observations:
            # sensitivity analysis

            full_pair = research_panel[[

                ticker,

                feature_name

            ]].dropna()

            full_pearson = calculate_safe_correlation(

                full_pair[feature_name],

                full_pair[ticker],

                method="pearson"
            )


            # Exclude latest observation in common sample

            reduced_pearson = calculate_safe_correlation(

                x.iloc[:-1],

                y.iloc[:-1],

                method="pearson"
            )


            # Classify timing of association

            timing = (

                "ECONOMIC_INDICATOR_LEADS"
                if lag > 0

                else "CONTEMPORANEOUS"
                if lag == 0

                else "ECONOMIC_INDICATOR_LAGS"
            )


            economic_lag_records.append({

                "Ticker": ticker,

                "Target": target,

                "Economic_Indicator": indicator,

                "Lag_Quarters": lag,

                "Relationship_Timing": timing,

                "Common_Observations": len(common_sample),

                "Pearson_R": pearson_r,

                "Spearman_R": spearman_r,

                "All_Available_Observations":
                    len(full_pair),

                "Pearson_All_Available":
                    full_pearson,

                "Pearson_Without_Latest":
                    reduced_pearson,

                "Latest_Observation_Impact":

                    pearson_r - reduced_pearson
            })


    # STEP 9: Build final economic correlation datasets

    economic_lag_engine_df = pd.DataFrame(

        economic_lag_records
    )

    economic_common_sample_df = pd.DataFrame(

        common_sample_records
    )


    # STEP 10: Mathematical quality assurance

    assert len(economic_lag_engine_df) == 162

    assert not economic_lag_engine_df.duplicated([

        "Ticker",

        "Target",

        "Economic_Indicator",

        "Lag_Quarters"

    ]).any()


    correlation_columns = [

        "Pearson_R",

        "Spearman_R",

        "Pearson_All_Available",

        "Pearson_Without_Latest"
    ]

    for column in correlation_columns:

        assert economic_lag_engine_df[column].dropna(

        ).abs().le(1 + 1e-10).all()


    # STEP 11: Isolate possible leading indicators

    leading_relationships_df = economic_lag_engine_df[

        economic_lag_engine_df["Lag_Quarters"].gt(0)

        & economic_lag_engine_df["Pearson_R"].notna()

    ].copy()

    leading_relationships_df["Absolute_Pearson"] = (

        leading_relationships_df["Pearson_R"].abs()
    )


    # Identify strongest observed leading relationship
    # per company, target and indicator

    strongest_leading_relationships_df = (

        leading_relationships_df.sort_values(

            ["Absolute_Pearson", "Lag_Quarters"],

            ascending=[False, True]
        )

        .groupby([

            "Ticker",

            "Target",

            "Economic_Indicator"

        ]).head(1)

        .reset_index(drop=True)
    )


    # STEP 12: Display statistical research results

    print("ECONOMIC LEAD-LAG CORRELATION ENGINE")
    print("=" * 60)

    print("Total relationships analyzed:",
          len(economic_lag_engine_df))

    print("Pearson and Spearman calculations:",
          2 * len(economic_lag_engine_df))


    print("\nFIXED COMMON HISTORICAL SAMPLES")

    display(economic_common_sample_df)


    print("\nCONTEMPORANEOUS ECONOMIC RELATIONSHIPS")

    display(

        economic_lag_engine_df[

            economic_lag_engine_df["Lag_Quarters"].eq(0)

            & economic_lag_engine_df["Target"]
              .eq("YoY_Growth_Pct")

        ][[

            "Ticker",

            "Economic_Indicator",

            "Common_Observations",

            "Pearson_R",

            "Spearman_R",

            "Pearson_All_Available"

        ]].round(3)
    )


    print("\nSTRONGEST OBSERVED LEADING RELATIONSHIPS")

    display(

        strongest_leading_relationships_df[[

            "Ticker",

            "Target",

            "Economic_Indicator",

            "Lag_Quarters",

            "Pearson_R",

            "Spearman_R",

            "Pearson_All_Available",

            "Latest_Observation_Impact"

        ]].round(3)
    )


    print("\nLAM RESEARCH - YOY ECONOMIC LAG MATRIX")

    display(

        economic_lag_engine_df[

            economic_lag_engine_df["Ticker"].eq("LRCX")

            & economic_lag_engine_df["Target"]
              .eq("YoY_Growth_Pct")

        ].pivot(

            index="Economic_Indicator",

            columns="Lag_Quarters",

            values="Pearson_R"

        ).round(3)
    )


    # STEP 13: Confirm original data preservation

    assert economic_financial_v2_df.equals(

        economic_backup_10d_df
    )

    assert economic_quarterly_v2_df.equals(

        quarterly_economic_backup_10d_df
    )

    print("\nLag direction validation: PASS")

    print("Correlation mathematical validation: PASS")

    print("Record uniqueness: PASS")

    print("Original dataset preservation: PASS")

    print("PHASE 10D: COMPLETE")


    # Original notebook cell 53
    # PHASE 10E: ECONOMIC LEAD-LAG VISUALIZATION

    indicator_labels = {

        "IP_YoY_Growth_Pct":
            "Industrial Production YoY Growth",

        "IP_QoQ_Growth_Pct":
            "Industrial Production QoQ Growth",

        "Capacity_Utilization_YoY_Change_Pp":
            "Capacity Utilization YoY Change",

        "Capacity_Utilization_QoQ_Change_Pp":
            "Capacity Utilization QoQ Change",

        "Capacity_Utilization_Pct":
            "Capacity Utilization Level"
    }


    # STEP 1: Generate correlation sensitivity charts

    for target, indicators in research_specifications.items():

        target_label = (

            "YoY Revenue Growth"

            if target == "YoY_Growth_Pct"

            else "QoQ Revenue Growth"
        )

        for indicator in indicators:

            plot_data = economic_lag_engine_df[

                economic_lag_engine_df["Target"].eq(target)

                & economic_lag_engine_df[
                    "Economic_Indicator"
                ].eq(indicator)
            ]


            plt.figure(figsize=(11, 5))


            for ticker, group in plot_data.groupby(
                "Ticker"
            ):

                group = group.sort_values(
                    "Lag_Quarters"
                )

                plt.plot(

                    group["Lag_Quarters"],

                    group["Pearson_R"],

                    marker="o",

                    linewidth=2,

                    label=company_names[ticker]
                )


            # Reference boundaries

            plt.axhline(

                0,

                linestyle="--",

                alpha=0.6
            )

            plt.axvline(

                0,

                linestyle=":",

                alpha=0.8
            )


            # Highlight positive lag region

            plt.axvspan(

                0.5,

                4.5,

                alpha=0.08,

                label="Economic indicator leads"
            )


            plt.xticks(range(-4, 5))

            plt.xlim(-4.5, 4.5)

            plt.ylim(-1.05, 1.05)

            plt.xlabel(

                "Quarterly Lag "
                "(Positive = Economic Indicator Leads)"
            )

            plt.ylabel("Pearson Correlation")

            plt.title(

                f"{indicator_labels[indicator]}\n"

                f"Association with {target_label}"
            )

            plt.legend()

            plt.grid(alpha=0.25)

            plt.tight_layout()

            plt.close()


    # STEP 2: Consolidated Lam Research economic heatmap

    lam_economic_matrix_df = (

        economic_lag_engine_df[

            economic_lag_engine_df["Ticker"].eq("LRCX")

            & economic_lag_engine_df["Target"]
              .eq("YoY_Growth_Pct")

        ].pivot(

            index="Economic_Indicator",

            columns="Lag_Quarters",

            values="Pearson_R"
        )
    )

    lam_economic_matrix_df = (

        lam_economic_matrix_df.reindex(

            columns=range(-4, 5)
        )
    )


    fig, ax = plt.subplots(figsize=(13, 5))

    heatmap = ax.imshow(

        lam_economic_matrix_df.to_numpy(),

        cmap="coolwarm",

        vmin=-1,

        vmax=1,

        aspect="auto"
    )

    ax.set_xticks(range(9))

    ax.set_xticklabels(range(-4, 5))

    ax.set_yticks(

        range(len(lam_economic_matrix_df))
    )

    ax.set_yticklabels([

        indicator_labels[indicator]

        for indicator in lam_economic_matrix_df.index
    ])


    # Annotate each actual correlation coefficient

    for i in range(len(lam_economic_matrix_df)):

        for j in range(9):

            value = lam_economic_matrix_df.iloc[i, j]

            annotation = (

                f"{value:.2f}"

                if pd.notna(value)

                else "N/A"
            )

            ax.text(

                j,

                i,

                annotation,

                ha="center",

                va="center"
            )


    ax.set_title(

        "Lam Research - Economic Lead-Lag "
        "Correlation Heatmap"
    )

    ax.set_xlabel(

        "Quarterly Lag "
        "(Positive = Economic Indicator Leads)"
    )

    fig.colorbar(

        heatmap,

        ax=ax,

        label="Pearson Correlation"
    )

    plt.tight_layout()

    plt.close()

    print("PHASE 10E: COMPLETE")

    return {'economic_file_map_v2': economic_file_map_v2, 'economic_financial_v2_df': economic_financial_v2_df, 'economic_lag_engine_df': economic_lag_engine_df, 'economic_monthly_v2_df': economic_monthly_v2_df, 'economic_quarterly_v2_df': economic_quarterly_v2_df, 'economic_source_audit_v2_df': economic_source_audit_v2_df, 'pd': pd}
