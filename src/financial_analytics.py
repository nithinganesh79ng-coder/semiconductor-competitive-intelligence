"""Reproducible snapshot stage, adapted from original notebook cells 36, 37, 38, 39, 40."""
from .common import display

def run(conn_v2, np, pd):
    # Original notebook cell 36
    # PHASE 8B: SQL REVENUE GROWTH ANALYSIS

    revenue_growth_query_v2 = """

    WITH historical_revenue AS (

        SELECT

            Ticker,

            Fiscal_Year,

            Fiscal_Quarter,

            Calendar_Quarter,

            date(Quarter_End) AS Quarter_End,

            Revenue,

            Fiscal_Year * 4 + Fiscal_Quarter
                AS Quarter_Index,


            -- Retrieve previous quarter revenue

            LAG(Revenue, 1) OVER (

                PARTITION BY Ticker

                ORDER BY Fiscal_Year, Fiscal_Quarter

            ) AS Previous_Quarter_Revenue,


            -- Retrieve previous year revenue

            LAG(Revenue, 4) OVER (

                PARTITION BY Ticker

                ORDER BY Fiscal_Year, Fiscal_Quarter

            ) AS Previous_Year_Revenue,


            -- Validate chronological continuity

            LAG(Fiscal_Year * 4 + Fiscal_Quarter, 1)
            OVER (

                PARTITION BY Ticker

                ORDER BY Fiscal_Year, Fiscal_Quarter

            ) AS Previous_Quarter_Index,


            LAG(Fiscal_Year * 4 + Fiscal_Quarter, 4)
            OVER (

                PARTITION BY Ticker

                ORDER BY Fiscal_Year, Fiscal_Quarter

            ) AS Previous_Year_Index

        FROM quarterly_financials
    )


    SELECT

        Ticker,

        Fiscal_Year,

        Fiscal_Quarter,

        Calendar_Quarter,

        Quarter_End,

        Revenue,

        Revenue / 1000000000.0
            AS Revenue_Billions,


        -- Calculate quarter-over-quarter growth

        CASE

            WHEN Ticker = 'AMAT'
                AND Fiscal_Year = 2018
                AND Fiscal_Quarter = 1

            THEN NULL

            WHEN Quarter_Index - Previous_Quarter_Index = 1

            THEN 100.0 * (
                CAST(Revenue AS REAL)
                / NULLIF(Previous_Quarter_Revenue, 0)
                - 1
            )

        END AS QoQ_Growth_Pct,


        -- Calculate year-over-year growth

        CASE

            WHEN Ticker = 'AMAT'
                AND Fiscal_Year = 2018

            THEN NULL

            WHEN Quarter_Index - Previous_Year_Index = 4

            THEN 100.0 * (
                CAST(Revenue AS REAL)
                / NULLIF(Previous_Year_Revenue, 0)
                - 1
            )

        END AS YoY_Growth_Pct,


        -- Identify potential accounting basis issues

        CASE

            WHEN Ticker = 'AMAT'
                AND Fiscal_Year = 2018

            THEN 'ACCOUNTING_BASIS_REVIEW'

            ELSE 'STANDARD_COMPARISON'

        END AS Accounting_Basis_Status


    FROM historical_revenue

    WHERE Quarter_End >= '2018-01-01'

    ORDER BY Ticker, Quarter_End

    """


    # Execute SQL query using Python

    revenue_growth_v2_df = pd.read_sql_query(
        revenue_growth_query_v2,
        conn_v2
    )


    # Validate analytical dataset

    assert len(revenue_growth_v2_df) == 105

    assert revenue_growth_v2_df["Revenue"].notna().all()

    assert not revenue_growth_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]).any()


    # Display quarterly financial growth

    print("SEMICONDUCTOR REVENUE GROWTH ANALYSIS")
    print("=" * 60)

    print("Company-quarter records:",
          len(revenue_growth_v2_df))

    print("\nLATEST FOUR QUARTERS BY COMPANY")

    display(
        revenue_growth_v2_df
        .groupby("Ticker")
        .tail(4)
        .round(2)
    )

    print("\nLATEST AVAILABLE COMPANY RESULTS")

    display(
        revenue_growth_v2_df
        .groupby("Ticker")
        .tail(1)[[
            "Ticker",
            "Quarter_End",
            "Revenue_Billions",
            "QoQ_Growth_Pct",
            "YoY_Growth_Pct"
        ]]
        .round(2)
    )

    print("\nGROWTH METRIC COVERAGE")

    display(
        revenue_growth_v2_df
        .groupby("Ticker")[[
            "QoQ_Growth_Pct",
            "YoY_Growth_Pct"
        ]]
        .count()
    )

    print("\nACCOUNTING BASIS REVIEW RECORDS")

    display(
        revenue_growth_v2_df[
            revenue_growth_v2_df["Accounting_Basis_Status"]
            .eq("ACCOUNTING_BASIS_REVIEW")
        ].round(2)
    )

    print("\nSQL ANALYTICAL VALIDATION: PASS")
    print("PHASE 8B: COMPLETE")


    # Original notebook cell 37
    # PHASE 8C: ADVANCED SQL - TTM REVENUE AND PEER RANKINGS

    ttm_query_v2 = """

    WITH base AS (

        SELECT
            Ticker,
            Fiscal_Year,
            Fiscal_Quarter,
            Calendar_Quarter,
            date(Quarter_End) AS Quarter_End,
            Revenue,

            Fiscal_Year * 4 + Fiscal_Quarter
                AS Quarter_Index

        FROM quarterly_financials
    ),


    rolling_revenue AS (

        SELECT
            *,

            SUM(Revenue) OVER (
                PARTITION BY Ticker
                ORDER BY Quarter_Index
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS Rolling_Revenue,

            COUNT(Revenue) OVER (
                PARTITION BY Ticker
                ORDER BY Quarter_Index
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS Rolling_Count,

            MIN(Quarter_Index) OVER (
                PARTITION BY Ticker
                ORDER BY Quarter_Index
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ) AS Window_Start_Index

        FROM base
    ),


    validated_ttm AS (

        SELECT
            *,

            CASE
                WHEN Rolling_Count = 4
                    AND Quarter_Index - Window_Start_Index = 3

                THEN Rolling_Revenue

            END AS TTM_Revenue

        FROM rolling_revenue
    ),


    ttm_growth AS (

        SELECT
            current.*,

            previous.TTM_Revenue
                AS Previous_Year_TTM,

            CASE

                -- Exclude unresolved AMAT accounting-basis
                -- comparisons involving pre-FY2018 data

                WHEN current.Ticker = 'AMAT'
                    AND previous.Quarter_Index < 2018 * 4 + 4

                THEN NULL

                ELSE 100.0 * (
                    CAST(current.TTM_Revenue AS REAL)
                    / NULLIF(previous.TTM_Revenue, 0)
                    - 1
                )

            END AS TTM_YoY_Growth_Pct

        FROM validated_ttm AS current

        LEFT JOIN validated_ttm AS previous
            ON current.Ticker = previous.Ticker
            AND current.Quarter_Index =
                previous.Quarter_Index + 4
    ),


    peer_comparison AS (

        SELECT
            *,

            COUNT(TTM_Revenue) OVER (
                PARTITION BY Calendar_Quarter
            ) AS Peer_Count,

            SUM(TTM_Revenue) OVER (
                PARTITION BY Calendar_Quarter
            ) AS Peer_Total_TTM_Revenue,

            DENSE_RANK() OVER (
                PARTITION BY Calendar_Quarter
                ORDER BY TTM_Revenue DESC
            ) AS Preliminary_Rank

        FROM ttm_growth
    )


    SELECT

        p.Ticker,

        c.Company,

        p.Fiscal_Year,

        p.Fiscal_Quarter,

        p.Calendar_Quarter,

        p.Quarter_End,

        p.Revenue,

        p.TTM_Revenue,

        p.TTM_Revenue / 1000000000.0
            AS TTM_Revenue_Billions,

        p.TTM_YoY_Growth_Pct,

        p.Peer_Count,

        CASE

            WHEN p.Peer_Count = 3

            THEN p.Preliminary_Rank

        END AS TTM_Revenue_Rank,

        CASE

            WHEN p.Peer_Count = 3

            THEN 100.0 * (
                CAST(p.TTM_Revenue AS REAL)
                / NULLIF(p.Peer_Total_TTM_Revenue, 0)
            )

        END AS Three_Peer_Revenue_Share_Pct

    FROM peer_comparison AS p

    INNER JOIN companies AS c
        ON p.Ticker = c.Ticker

    WHERE p.Quarter_End >= '2018-01-01'

    ORDER BY p.Ticker, p.Quarter_End

    """


    # Execute advanced SQL query

    ttm_analysis_v2_df = pd.read_sql_query(
        ttm_query_v2,
        conn_v2
    )


    # Quality assurance controls

    assert len(ttm_analysis_v2_df) == 105

    assert not ttm_analysis_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]).any()


    # Verify peer revenue shares sum to 100%
    # Only when all three TTM figures are available

    complete_peers = ttm_analysis_v2_df[
        ttm_analysis_v2_df["Peer_Count"].eq(3)
    ]

    peer_share_totals = (
        complete_peers
        .groupby("Calendar_Quarter")[
            "Three_Peer_Revenue_Share_Pct"
        ]
        .sum()
    )

    assert np.allclose(
        peer_share_totals.values,
        100
    )


    # Display results

    print("ADVANCED TTM REVENUE ANALYSIS")
    print("=" * 60)

    print("Company-quarter records:",
          len(ttm_analysis_v2_df))

    print("\nLATEST FOUR QUARTERS BY COMPANY")

    display(
        ttm_analysis_v2_df.groupby("Ticker").tail(4)[[
            "Ticker",
            "Quarter_End",
            "TTM_Revenue_Billions",
            "TTM_YoY_Growth_Pct",
            "TTM_Revenue_Rank",
            "Three_Peer_Revenue_Share_Pct"
        ]].round(2)
    )


    print("\nLATEST COMPETITIVE REVENUE RANKINGS")

    latest_common_period = (
        complete_peers["Calendar_Quarter"].max()
    )

    latest_ttm_rankings_df = complete_peers[
        complete_peers["Calendar_Quarter"]
        .eq(latest_common_period)
    ].sort_values("TTM_Revenue_Rank")

    display(
        latest_ttm_rankings_df[[
            "Company",
            "Quarter_End",
            "TTM_Revenue_Billions",
            "TTM_YoY_Growth_Pct",
            "TTM_Revenue_Rank",
            "Three_Peer_Revenue_Share_Pct"
        ]].round(2)
    )


    print("\nTTM COVERAGE BY COMPANY")

    display(
        ttm_analysis_v2_df.groupby("Ticker")[[
            "TTM_Revenue",
            "TTM_YoY_Growth_Pct"
        ]].count()
    )

    print("\nPeer revenue share validation: PASS")
    print("Record uniqueness validation: PASS")
    print("PHASE 8C: COMPLETE")


    # Original notebook cell 38
    # PHASE 8D: SQL FINANCIAL KPI AND DATA LINEAGE ENGINE

    financial_kpi_query_v2 = """

    WITH lineage_summary AS (

        SELECT

            Ticker,

            Fiscal_Year,

            Fiscal_Quarter,


            MAX(
                CASE
                    WHEN Financial_Metric = 'Gross_Profit'
                    THEN Selection_Method
                END
            ) AS Gross_Profit_Method,


            MAX(
                CASE
                    WHEN Financial_Metric = 'Operating_Income'
                    THEN Selection_Method
                END
            ) AS Operating_Income_Method,


            MAX(
                CASE
                    WHEN Financial_Metric = 'Net_Income'
                    THEN Selection_Method
                END
            ) AS Net_Income_Method,


            MAX(
                CASE
                    WHEN Financial_Metric = 'Operating_Cash_Flow'
                    THEN Selection_Method
                END
            ) AS Cash_Flow_Method,


            MAX(
                CASE
                    WHEN Financial_Metric = 'Capital_Expenditure'
                    THEN Selection_Method
                END
            ) AS CapEx_Method,


            COUNT(Value) AS Available_Financial_Metrics

        FROM quarterly_lineage

        GROUP BY
            Ticker,
            Fiscal_Year,
            Fiscal_Quarter
    ),


    financial_kpis AS (

        SELECT

            q.Ticker,

            c.Company,

            q.Fiscal_Year,

            q.Fiscal_Quarter,

            q.Calendar_Quarter,

            date(q.Quarter_End) AS Quarter_End,


            -- Foundational financial figures

            q.Revenue,

            q.Gross_Profit,

            q.Operating_Income,

            q.Net_Income,

            q.Operating_Cash_Flow,

            q.Capital_Expenditure,


            -- Profitability ratios

            100.0 * q.Gross_Profit
                / NULLIF(q.Revenue, 0)
                AS Gross_Margin_Pct,

            100.0 * q.Operating_Income
                / NULLIF(q.Revenue, 0)
                AS Operating_Margin_Pct,

            100.0 * q.Net_Income
                / NULLIF(q.Revenue, 0)
                AS Net_Margin_Pct,


            -- Research and expenditure ratios

            100.0 * q.R_and_D
                / NULLIF(q.Revenue, 0)
                AS R_and_D_Intensity_Pct,

            100.0 * q.SG_and_A
                / NULLIF(q.Revenue, 0)
                AS SG_and_A_Intensity_Pct,

            100.0 * q.Capital_Expenditure
                / NULLIF(q.Revenue, 0)
                AS CapEx_Intensity_Pct,


            -- Cash generation

            q.Operating_Cash_Flow
                - q.Capital_Expenditure
                AS Free_Cash_Flow,

            100.0 * (
                q.Operating_Cash_Flow
                - q.Capital_Expenditure
            ) / NULLIF(q.Revenue, 0)
                AS FCF_Margin_Pct,


            -- Short-term liquidity

            CAST(q.Current_Assets AS REAL)
                / NULLIF(q.Current_Liabilities, 0)
                AS Current_Ratio,


            -- Cash conversion

            CASE

                WHEN q.Net_Income > 0

                THEN CAST(q.Operating_Cash_Flow AS REAL)
                    / q.Net_Income

            END AS Cash_Conversion_Ratio,


            -- Attach data quality and lineage information

            l.Gross_Profit_Method,

            l.Operating_Income_Method,

            l.Net_Income_Method,

            l.Cash_Flow_Method,

            l.CapEx_Method,

            l.Available_Financial_Metrics,

            100.0 * l.Available_Financial_Metrics / 15.0
                AS Financial_Completeness_Pct

        FROM quarterly_financials AS q

        INNER JOIN companies AS c

            ON q.Ticker = c.Ticker

        INNER JOIN lineage_summary AS l

            ON q.Ticker = l.Ticker

            AND q.Fiscal_Year = l.Fiscal_Year

            AND q.Fiscal_Quarter = l.Fiscal_Quarter
    )


    SELECT *

    FROM financial_kpis

    WHERE Quarter_End >= '2018-01-01'

    ORDER BY Ticker, Quarter_End

    """


    # Execute SQL financial KPI engine

    financial_kpi_v2_df = pd.read_sql_query(
        financial_kpi_query_v2,
        conn_v2
    )


    # Data quality controls

    assert len(financial_kpi_v2_df) == 105

    assert not financial_kpi_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]).any()

    assert financial_kpi_v2_df[
        "Available_Financial_Metrics"
    ].between(0, 15).all()


    # Verify FCF calculations

    fcf_check = financial_kpi_v2_df[
        financial_kpi_v2_df["Free_Cash_Flow"].notna()
    ]

    assert np.allclose(
        fcf_check["Free_Cash_Flow"],
        fcf_check["Operating_Cash_Flow"]
        - fcf_check["Capital_Expenditure"]
    )


    # Prepare latest available company results

    latest_kpi_v2_df = (
        financial_kpi_v2_df.groupby("Ticker").tail(1)
    )


    print("FINANCIAL KPI ENGINE")
    print("=" * 60)

    print("Company-quarter records:",
          len(financial_kpi_v2_df))


    print("\nLATEST PROFITABILITY METRICS")

    display(
        latest_kpi_v2_df[[
            "Ticker",
            "Quarter_End",
            "Gross_Margin_Pct",
            "Operating_Margin_Pct",
            "Net_Margin_Pct",
            "R_and_D_Intensity_Pct",
            "SG_and_A_Intensity_Pct"
        ]].round(2)
    )


    print("\nLATEST CASH FLOW AND LIQUIDITY METRICS")

    display(
        latest_kpi_v2_df[[
            "Ticker",
            "Free_Cash_Flow",
            "FCF_Margin_Pct",
            "Current_Ratio",
            "Cash_Conversion_Ratio",
            "CapEx_Intensity_Pct"
        ]].round(2)
    )


    print("\nFINANCIAL METRIC SOURCE METHODOLOGY")

    display(
        latest_kpi_v2_df[[
            "Ticker",
            "Gross_Profit_Method",
            "Operating_Income_Method",
            "Net_Income_Method",
            "Cash_Flow_Method",
            "CapEx_Method",
            "Financial_Completeness_Pct"
        ]].round(2)
    )


    print("\nKPI COVERAGE BY COMPANY")

    kpi_columns = [
        "Gross_Margin_Pct",
        "Operating_Margin_Pct",
        "Net_Margin_Pct",
        "R_and_D_Intensity_Pct",
        "SG_and_A_Intensity_Pct",
        "FCF_Margin_Pct",
        "Current_Ratio",
        "Cash_Conversion_Ratio",
        "CapEx_Intensity_Pct"
    ]

    display(
        financial_kpi_v2_df
        .groupby("Ticker")[kpi_columns]
        .agg(lambda x: x.notna().mean() * 100)
        .T
        .round(2)
    )

    print("\nFinancial KPI validation: PASS")
    print("PHASE 8D: COMPLETE")


    # Original notebook cell 39
    # PHASE 8E: ADVANCED CAPITAL EFFICIENCY AND DUPONT ANALYSIS

    dupont_query_v2 = """

    WITH base AS (

        SELECT

            q.*,

            q.Fiscal_Year * 4 + q.Fiscal_Quarter
                AS Quarter_Index,

            -- Flag potentially inconsistent KLA net income definitions

            CASE

                WHEN q.Ticker = 'KLAC'
                    AND (
                        COALESCE(l.Source_Tags, '') = ''
                        OR INSTR(
                            COALESCE(l.Source_Tags, ''),
                            'ProfitLoss'
                        ) > 0
                        OR INSTR(
                            COALESCE(l.Source_Tags, ''),
                            'NetIncomeLoss'
                        ) = 0
                    )

                THEN 1

                ELSE 0

            END AS Net_Definition_Review

        FROM quarterly_financials AS q

        LEFT JOIN quarterly_lineage AS l

            ON q.Ticker = l.Ticker

            AND q.Fiscal_Year = l.Fiscal_Year

            AND q.Fiscal_Quarter = l.Fiscal_Quarter

            AND l.Financial_Metric = 'Net_Income'
    ),


    rolling_financials AS (

        SELECT

            *,

            SUM(Revenue) OVER w
                AS Rolling_Revenue,

            SUM(Net_Income) OVER w
                AS Rolling_Net_Income,

            COUNT(Revenue) OVER w
                AS Revenue_Count,

            COUNT(Net_Income) OVER w
                AS Income_Count,

            MIN(Quarter_Index) OVER w
                AS Window_Start,

            SUM(Net_Definition_Review) OVER w
                AS Definition_Review_Count

        FROM base

        WINDOW w AS (

            PARTITION BY Ticker

            ORDER BY Quarter_Index

            ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
        )
    ),


    validated_ttm AS (

        SELECT

            *,

            CASE

                WHEN Revenue_Count = 4

                    AND Quarter_Index - Window_Start = 3

                    AND NOT (
                        Ticker = 'AMAT'
                        AND Quarter_Index < 2018 * 4 + 4
                    )

                THEN Rolling_Revenue

            END AS TTM_Revenue,


            CASE

                WHEN Income_Count = 4

                    AND Quarter_Index - Window_Start = 3

                    AND Definition_Review_Count = 0

                    AND NOT (
                        Ticker = 'AMAT'
                        AND Quarter_Index < 2018 * 4 + 4
                    )

                THEN Rolling_Net_Income

            END AS TTM_Net_Income

        FROM rolling_financials
    ),


    capital_base AS (

        SELECT

            c.*,

            p.Total_Assets
                AS Beginning_Assets,

            p.Shareholders_Equity
                AS Beginning_Equity,


            CASE

                WHEN c.Total_Assets > 0
                    AND p.Total_Assets > 0

                THEN (
                    c.Total_Assets + p.Total_Assets
                ) / 2.0

            END AS Average_Assets,


            CASE

                WHEN c.Shareholders_Equity > 0
                    AND p.Shareholders_Equity > 0

                THEN (
                    c.Shareholders_Equity
                    + p.Shareholders_Equity
                ) / 2.0

            END AS Average_Equity,


            h.TTM_Revenue
                AS TTM_Revenue_5Y_Ago

        FROM validated_ttm AS c

        -- Beginning balance sheet: four quarters earlier

        LEFT JOIN validated_ttm AS p

            ON c.Ticker = p.Ticker

            AND c.Quarter_Index = p.Quarter_Index + 4


        -- Historical TTM revenue: twenty quarters earlier

        LEFT JOIN validated_ttm AS h

            ON c.Ticker = h.Ticker

            AND c.Quarter_Index = h.Quarter_Index + 20
    )


    SELECT

        Ticker,

        Fiscal_Year,

        Fiscal_Quarter,

        Calendar_Quarter,

        date(Quarter_End) AS Quarter_End,

        TTM_Revenue,

        TTM_Net_Income,

        TTM_Revenue_5Y_Ago,

        Beginning_Assets,

        Beginning_Equity,

        Total_Assets AS Ending_Assets,

        Shareholders_Equity AS Ending_Equity,

        Average_Assets,

        Average_Equity,


        -- TTM profit margin

        100.0 * TTM_Net_Income
            / NULLIF(TTM_Revenue, 0)
            AS TTM_Net_Margin_Pct,


        -- Return on assets

        100.0 * TTM_Net_Income
            / NULLIF(Average_Assets, 0)
            AS ROA_Pct,


        -- Return on equity

        100.0 * TTM_Net_Income
            / NULLIF(Average_Equity, 0)
            AS ROE_Pct,


        -- Asset turnover

        CAST(TTM_Revenue AS REAL)
            / NULLIF(Average_Assets, 0)
            AS Asset_Turnover,


        -- Equity multiplier

        CAST(Average_Assets AS REAL)
            / NULLIF(Average_Equity, 0)
            AS Equity_Multiplier,

        Definition_Review_Count


    FROM capital_base

    WHERE Quarter_End >= '2018-01-01'

    ORDER BY Ticker, Quarter_End

    """


    # STEP 1: Execute SQL query

    dupont_v2_df = pd.read_sql_query(
        dupont_query_v2,
        conn_v2
    )


    # STEP 2: Validate dataset structure

    assert len(dupont_v2_df) == 105

    assert not dupont_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter"
    ]).any()


    # STEP 3: Calculate DuPont return on equity

    dupont_v2_df["DuPont_ROE_Pct"] = (

        dupont_v2_df["TTM_Net_Margin_Pct"]

        * dupont_v2_df["Asset_Turnover"]

        * dupont_v2_df["Equity_Multiplier"]
    )


    # STEP 4: Compare direct ROE with DuPont ROE

    dupont_v2_df["DuPont_Difference"] = (

        dupont_v2_df["ROE_Pct"]

        - dupont_v2_df["DuPont_ROE_Pct"]
    )

    valid_dupont = dupont_v2_df.dropna(
        subset=["ROE_Pct", "DuPont_ROE_Pct"]
    )

    assert len(valid_dupont) > 0

    np.testing.assert_allclose(

        valid_dupont["ROE_Pct"],

        valid_dupont["DuPont_ROE_Pct"],

        rtol=1e-10,

        atol=1e-8
    )


    # STEP 5: Display latest capital efficiency results

    latest_dupont_v2_df = (
        dupont_v2_df.groupby("Ticker").tail(1)
    )

    print("ADVANCED CAPITAL EFFICIENCY ANALYSIS")
    print("=" * 60)

    display(
        latest_dupont_v2_df[[
            "Ticker",
            "Quarter_End",
            "TTM_Net_Margin_Pct",
            "ROA_Pct",
            "ROE_Pct",
            "Asset_Turnover",
            "Equity_Multiplier",
            "DuPont_ROE_Pct"
        ]].round(2)
    )

    print("\nDUPONT VALIDATION SUMMARY")

    print("Testable DuPont identities:",
          len(valid_dupont))

    print(
        "Maximum absolute difference:",
        valid_dupont["DuPont_Difference"].abs().max()
    )

    print("\nCAPITAL EFFICIENCY METRIC COVERAGE")

    display(
        dupont_v2_df.groupby("Ticker")[[
            "ROA_Pct",
            "ROE_Pct",
            "Asset_Turnover",
            "Equity_Multiplier"
        ]]
        .count()
    )

    print("\nDuPont mathematical validation: PASS")
    print("PHASE 8E: COMPLETE")


    # Original notebook cell 40
    # PHASE 8F: LONG-TERM COMPOUNDED REVENUE GROWTH

    # Preserve Phase 8E dataset

    long_term_growth_v2_df = dupont_v2_df.copy(
        deep=True
    )


    # STEP 1: Identify valid five-year comparisons

    valid_cagr = (

        long_term_growth_v2_df["TTM_Revenue"].gt(0)

        & long_term_growth_v2_df[
            "TTM_Revenue_5Y_Ago"
        ].gt(0)
    )


    # STEP 2: Initialize analytical variables

    long_term_growth_v2_df["Revenue_CAGR_5Y_Pct"] = np.nan

    long_term_growth_v2_df["Revenue_Multiple_5Y"] = np.nan

    long_term_growth_v2_df["Absolute_Growth_5Y_Billions"] = np.nan


    # STEP 3: Calculate compounded revenue multiple

    growth_multiple = (

        long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue"
        ]

        / long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue_5Y_Ago"
        ]
    )

    long_term_growth_v2_df.loc[
        valid_cagr, "Revenue_Multiple_5Y"
    ] = growth_multiple


    # STEP 4: Calculate five-year CAGR

    long_term_growth_v2_df.loc[
        valid_cagr, "Revenue_CAGR_5Y_Pct"
    ] = (

        np.power(growth_multiple, 1 / 5) - 1

    ) * 100


    # STEP 5: Calculate absolute revenue growth

    long_term_growth_v2_df.loc[
        valid_cagr, "Absolute_Growth_5Y_Billions"
    ] = (

        long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue"
        ]

        - long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue_5Y_Ago"
        ]

    ) / 1e9


    # STEP 6: Mathematically reconstruct ending revenue

    reconstructed_revenue = (

        long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue_5Y_Ago"
        ]

        * np.power(

            1 + long_term_growth_v2_df.loc[
                valid_cagr, "Revenue_CAGR_5Y_Pct"
            ] / 100,

            5
        )
    )

    assert valid_cagr.sum() > 0

    np.testing.assert_allclose(

        reconstructed_revenue,

        long_term_growth_v2_df.loc[
            valid_cagr, "TTM_Revenue"
        ],

        rtol=1e-10
    )


    # STEP 7: Convert revenue to billions

    long_term_growth_v2_df["Current_TTM_Billions"] = (

        long_term_growth_v2_df["TTM_Revenue"] / 1e9
    )

    long_term_growth_v2_df["Historical_TTM_Billions"] = (

        long_term_growth_v2_df["TTM_Revenue_5Y_Ago"] / 1e9
    )


    # STEP 8: Extract latest comparable company results

    latest_cagr_v2_df = (

        long_term_growth_v2_df.groupby("Ticker")

        .tail(1)

        .sort_values(
            "Revenue_CAGR_5Y_Pct",
            ascending=False
        )
    )


    print("FIVE-YEAR COMPOUNDED REVENUE GROWTH")
    print("=" * 60)

    display(
        latest_cagr_v2_df[[
            "Ticker",
            "Quarter_End",
            "Historical_TTM_Billions",
            "Current_TTM_Billions",
            "Revenue_Multiple_5Y",
            "Revenue_CAGR_5Y_Pct",
            "Absolute_Growth_5Y_Billions"
        ]].round(2)
    )


    print("\nHISTORICAL CAGR COVERAGE")

    display(
        long_term_growth_v2_df.groupby("Ticker")[
            "Revenue_CAGR_5Y_Pct"
        ].count()
    )

    print("\nTestable CAGR calculations:",
          valid_cagr.sum())

    print("CAGR mathematical validation: PASS")
    print("PHASE 8F: COMPLETE")

    return {'dupont_v2_df': dupont_v2_df, 'financial_kpi_v2_df': financial_kpi_v2_df, 'long_term_growth_v2_df': long_term_growth_v2_df, 'revenue_growth_v2_df': revenue_growth_v2_df, 'ttm_analysis_v2_df': ttm_analysis_v2_df}
