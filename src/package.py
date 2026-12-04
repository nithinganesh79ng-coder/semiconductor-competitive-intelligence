"""Reproducible snapshot stage, adapted from original notebook cells 56, 57, 58."""
from .common import display

def run(annual_reconciliation_v2_df, anomaly_engine_df, autocorrelation_df, conn_v2, correlation_engine_df, dashboard_figures, dashboard_path, descriptive_stats_df, economic_file_map_v2, economic_financial_v2_df, economic_lag_engine_df, economic_monthly_v2_df, economic_quarterly_v2_df, economic_source_audit_v2_df, financial_alerts_df, financial_kpi_v2_df, long_term_growth_v2_df, pd, quarterly_final_review_df, revenue_growth_v2_df, rolling_analysis_df, rolling_peer_correlation_df, source_dir, ttm_analysis_v2_df, work_dir):
    # Original notebook cell 56
    # PHASE 12A: INTEGRATED ANALYTICAL DATABASE

    import sqlite3
    from pathlib import Path
    from uuid import uuid4

    # STEP 1: Create separate portfolio directory

    portfolio_root = Path(
        str(work_dir / "Semiconductor_Intelligence_Portfolio_")
        + uuid4().hex[:6]
    )

    portfolio_root.mkdir()

    database_folder = portfolio_root / "database"
    database_folder.mkdir()

    exports_folder = portfolio_root / "analytical_exports"
    exports_folder.mkdir()

    dashboard_folder = portfolio_root / "dashboard"
    dashboard_folder.mkdir()

    sources_folder = portfolio_root / "source_data"
    sources_folder.mkdir()

    documentation_folder = portfolio_root / "documentation"
    documentation_folder.mkdir()


    # STEP 2: Preserve original SQLite database

    original_table_count = conn_v2.execute("""

    SELECT COUNT(*)
    FROM sqlite_master
    WHERE type = 'table'

    """).fetchone()[0]

    assert original_table_count == 9

    integrated_db_path = (
        database_folder / "semiconductor_intelligence.db"
    )

    integrated_conn = sqlite3.connect(
        str(integrated_db_path)
    )

    conn_v2.backup(integrated_conn)

    print("Original database copied successfully.")


    # STEP 3: Define additional analytical tables

    analytical_tables = {

        # Financial analytics

        "revenue_growth": revenue_growth_v2_df,

        "ttm_analysis": ttm_analysis_v2_df,

        "financial_kpis": financial_kpi_v2_df,

        "capital_efficiency": long_term_growth_v2_df,


        # Statistical intelligence

        "descriptive_statistics": descriptive_stats_df,

        "rolling_statistics": rolling_analysis_df,

        "anomaly_evaluations": anomaly_engine_df,

        "peer_correlations": correlation_engine_df,

        "autocorrelations": autocorrelation_df,

        "rolling_peer_correlations":
            rolling_peer_correlation_df,


        # Economic intelligence

        "economic_monthly": economic_monthly_v2_df,

        "economic_quarterly": economic_quarterly_v2_df,

        "economic_source_audit":
            economic_source_audit_v2_df,

        "economic_financial": economic_financial_v2_df,

        "economic_lag_correlations":
            economic_lag_engine_df
    }

    assert len(analytical_tables) == 15


    # STEP 4: Reusable SQL-compatible data preparation

    def prepare_sql_dataframe(dataframe):

        result = dataframe.copy(deep=True)

        for column in result.columns:

            if isinstance(
                result[column].dtype,
                pd.PeriodDtype
            ):

                result[column] = (
                    result[column].astype("string")
                )

        return result


    # STEP 5: Load analytical tables and CSV exports

    analytical_database_audit = []

    for table_name, dataframe in analytical_tables.items():

        sql_ready_df = prepare_sql_dataframe(
            dataframe
        )

        sql_ready_df.to_sql(

            table_name,

            integrated_conn,

            if_exists="fail",

            index=False
        )

        actual_rows = integrated_conn.execute(

            f'SELECT COUNT(*) FROM "{table_name}"'

        ).fetchone()[0]

        assert actual_rows == len(dataframe)

        sql_ready_df.to_csv(

            exports_folder / f"{table_name}.csv",

            index=False
        )

        analytical_database_audit.append({

            "Table": table_name,

            "Expected_Rows": len(dataframe),

            "Actual_Rows": actual_rows,

            "Status": "PASS"
        })

        print(
            f"Created: {table_name} "
            f"| Rows: {actual_rows:,}"
        )


    # STEP 6: Create analytical indexes

    integrated_conn.executescript("""

    CREATE UNIQUE INDEX idx_revenue_growth_quarter
    ON revenue_growth (
        Ticker, Fiscal_Year, Fiscal_Quarter
    );

    CREATE UNIQUE INDEX idx_financial_kpi_quarter
    ON financial_kpis (
        Ticker, Fiscal_Year, Fiscal_Quarter
    );

    CREATE UNIQUE INDEX idx_economic_financial_quarter
    ON economic_financial (
        Ticker, Fiscal_Year, Fiscal_Quarter
    );

    CREATE UNIQUE INDEX idx_anomaly_evaluation
    ON anomaly_evaluations (
        Ticker, Fiscal_Year, Fiscal_Quarter, Metric
    );

    CREATE UNIQUE INDEX idx_economic_lag
    ON economic_lag_correlations (
        Ticker, Target, Economic_Indicator, Lag_Quarters
    );

    """)


    # STEP 7: Create executive SQL view

    integrated_conn.executescript("""

    CREATE VIEW executive_intelligence AS

    SELECT

        r.Ticker,

        c.Company,

        r.Fiscal_Year,

        r.Fiscal_Quarter,

        r.Calendar_Quarter,

        r.Quarter_End,

        r.Revenue_Billions,

        r.QoQ_Growth_Pct,

        r.YoY_Growth_Pct,

        t.TTM_Revenue_Billions,

        t.TTM_YoY_Growth_Pct,

        t.Three_Peer_Revenue_Share_Pct,

        k.Gross_Margin_Pct,

        k.Operating_Margin_Pct,

        k.Net_Margin_Pct,

        k.FCF_Margin_Pct,

        k.Operating_Income_Method,

        d.ROA_Pct,

        d.ROE_Pct,

        d.Revenue_CAGR_5Y_Pct,

        e.Industrial_Production_Index,

        e.IP_YoY_Growth_Pct,

        e.Capacity_Utilization_Pct,

        e.Capacity_Utilization_YoY_Change_Pp,

        a.Standard_Z_Score,

        a.Modified_Z_Score,

        a.Alert_Severity

    FROM revenue_growth AS r

    INNER JOIN companies AS c

        ON r.Ticker = c.Ticker

    LEFT JOIN ttm_analysis AS t

        USING (Ticker, Fiscal_Year, Fiscal_Quarter)

    LEFT JOIN financial_kpis AS k

        USING (Ticker, Fiscal_Year, Fiscal_Quarter)

    LEFT JOIN capital_efficiency AS d

        USING (Ticker, Fiscal_Year, Fiscal_Quarter)

    LEFT JOIN economic_financial AS e

        USING (Ticker, Fiscal_Year, Fiscal_Quarter)

    LEFT JOIN anomaly_evaluations AS a

        ON r.Ticker = a.Ticker

        AND r.Fiscal_Year = a.Fiscal_Year

        AND r.Fiscal_Quarter = a.Fiscal_Quarter

        AND a.Metric = 'YoY_Growth_Pct';

    """)

    integrated_conn.commit()


    # STEP 8: Test executive intelligence view

    executive_intelligence_df = pd.read_sql_query(

        """

        SELECT *

        FROM executive_intelligence

        ORDER BY Ticker, Quarter_End

        """,

        integrated_conn
    )

    assert len(executive_intelligence_df) == 105

    assert not executive_intelligence_df.duplicated([

        "Ticker",

        "Fiscal_Year",

        "Fiscal_Quarter"

    ]).any()

    executive_intelligence_df.to_csv(

        exports_folder / "executive_intelligence.csv",

        index=False
    )


    # STEP 9: Database quality assurance

    integrated_table_names = pd.read_sql_query(

        """

        SELECT name

        FROM sqlite_master

        WHERE type = 'table'

        ORDER BY name

        """,

        integrated_conn
    )

    assert len(integrated_table_names) == 24

    integrated_integrity = integrated_conn.execute(

        "PRAGMA integrity_check"

    ).fetchone()[0]

    assert integrated_integrity == "ok"

    assert conn_v2.execute("""

    SELECT COUNT(*)

    FROM sqlite_master

    WHERE type = 'table'

    """).fetchone()[0] == 9


    # STEP 10: Calculate total integrated database rows

    integrated_database_records = []

    for table_name in integrated_table_names["name"]:

        row_count = integrated_conn.execute(

            f'SELECT COUNT(*) FROM "{table_name}"'

        ).fetchone()[0]

        integrated_database_records.append({

            "Table": table_name,

            "Rows": row_count
        })

    integrated_database_summary_df = pd.DataFrame(
        integrated_database_records
    )


    # STEP 11: Generate final database audit

    print("\nINTEGRATED DATABASE SUMMARY")
    print("=" * 60)

    display(integrated_database_summary_df)

    print("SQL tables:", len(integrated_table_names))

    print(
        "Total database rows:",
        integrated_database_summary_df["Rows"].sum()
    )

    print(
        "Executive intelligence view records:",
        len(executive_intelligence_df)
    )

    print("Database integrity:", integrated_integrity)

    print(
        "Database size (MB):",
        round(integrated_db_path.stat().st_size / 1e6, 2)
    )

    print("\nLATEST EXECUTIVE INTELLIGENCE")

    display(

        executive_intelligence_df

        .groupby("Ticker")

        .tail(1)[[

            "Ticker",

            "Quarter_End",

            "TTM_Revenue_Billions",

            "YoY_Growth_Pct",

            "ROA_Pct",

            "ROE_Pct",

            "Revenue_CAGR_5Y_Pct",

            "Standard_Z_Score",

            "Alert_Severity"

        ]].round(3)
    )

    print("\nAnalytical table validation: PASS")
    print("Executive view uniqueness: PASS")
    print("Database integrity: PASS")
    print("Original database preservation: PASS")

    print("\nPHASE 12A: COMPLETE")


    # Original notebook cell 57
    # PHASE 12A.1: EXECUTIVE SQL VIEW DEMONSTRATION

    executive_query = """

    SELECT
        Ticker,
        Quarter_End,
        YoY_Growth_Pct,
        ROE_Pct,
        Standard_Z_Score,
        Alert_Severity

    FROM executive_intelligence

    WHERE Ticker = 'LRCX'

    ORDER BY Quarter_End DESC

    LIMIT 5;

    """

    executive_query_results_df = pd.read_sql_query(
        executive_query,
        integrated_conn
    )

    print("LAM RESEARCH - EXECUTIVE INTELLIGENCE")
    print("=" * 60)

    display(executive_query_results_df.round(3))

    print("\nSQL executive view query: PASS")
    print("PHASE 12A.1: COMPLETE")

    # Original notebook cell 58
    # PHASE 12B: PORTFOLIO PACKAGING AND DATA PRESERVATION

    import shutil
    import hashlib
    import json
    import sys
    import importlib.metadata as metadata

    from datetime import datetime, timezone


    # STEP 1: Copy completed dashboard

    shutil.copy2(

        dashboard_path,

        dashboard_folder / "index.html"
    )


    # STEP 2: Preserve original financial source files

    source_copy_log = []

    for ticker in ["AMAT", "KLAC", "LRCX"]:

        source_file = Path(
            str(source_dir / f"{ticker}_CompanyFacts.json")
        )

        if source_file.exists():

            shutil.copy2(
                source_file,
                sources_folder / source_file.name
            )

            source_copy_log.append({

                "File": source_file.name,

                "Status": "COPIED"
            })

        else:

            source_copy_log.append({

                "File": source_file.name,

                "Status": "NOT_FOUND"
            })


    # STEP 3: Preserve exact economic source files

    for series_id, source_file in economic_file_map_v2.items():

        shutil.copy2(

            source_file,

            sources_folder / source_file.name
        )

        source_copy_log.append({

            "File": source_file.name,

            "Status": "COPIED"
        })


    source_copy_log_df = pd.DataFrame(
        source_copy_log
    )

    print("SOURCE DATA PRESERVATION")

    display(source_copy_log_df)


    # STEP 4: Export financial lineage and reconciliation

    quarterly_final_review_df.to_csv(

        exports_folder / "quarterly_financial_lineage.csv",

        index=False
    )

    annual_reconciliation_v2_df.to_csv(

        exports_folder / "annual_reconciliation.csv",

        index=False
    )

    integrated_database_summary_df.to_csv(

        documentation_folder / "database_inventory.csv",

        index=False
    )

    source_copy_log_df.to_csv(

        documentation_folder / "source_copy_log.csv",

        index=False
    )


    # STEP 5: Record software environment

    software_versions = {

        "Python": sys.version,

        "SQLite": sqlite3.sqlite_version
    }

    required_packages = [

        "pandas",

        "numpy",

        "scipy",

        "matplotlib",

        "plotly"
    ]

    for package in required_packages:

        try:

            software_versions[package] = (
                metadata.version(package)
            )

        except metadata.PackageNotFoundError:

            software_versions[package] = "NOT_INSTALLED"


    (documentation_folder / "software_environment.json").write_text(

        json.dumps(software_versions, indent=4),

        encoding="utf-8"
    )


    requirements_text = "\n".join(

        f"{package}=={software_versions[package]}"

        for package in required_packages

        if software_versions[package] != "NOT_INSTALLED"
    )

    (portfolio_root / "requirements-snapshot.txt").write_text(

        requirements_text + "\n",

        encoding="utf-8"
    )


    # STEP 6: Create project metadata

    project_metadata = {

        "Project":

            "Semiconductor Competitive Intelligence "
            "& Automated Data Pipeline",

        "Companies": ["AMAT", "KLAC", "LRCX"],

        "Primary_Research_Window": "2018-2026",

        "Financial_Disclosure_Cutoff": "2026-12-03",

        "Economic_Data_Vintage": "Uploaded FRED snapshot; "
            "historical release vintages not established",

        "Company_Quarter_Records":
            len(executive_intelligence_df),

        "SQL_Tables":
            len(integrated_table_names),

        "Primary_Financial_Coverage_Pct":

            float(

                quarterly_final_review_df.loc[

                    quarterly_final_review_df["Quarter_End"]
                    .ge("2018-01-01"),

                    "Value"

                ].notna().mean() * 100
            ),

        "Anomaly_Evaluations":
            len(anomaly_engine_df),

        "Financial_Alerts":
            len(financial_alerts_df),

        "High_Priority_Alerts":

            int(

                anomaly_engine_df["Alert_Severity"]
                .eq("HIGH_PRIORITY").sum()
            ),

        "Economic_Lead_Lag_Relationships":
            len(economic_lag_engine_df),

        "Interactive_Dashboard_Charts":
            len(dashboard_figures),

        "Generated_UTC":

            datetime.now(timezone.utc).isoformat(),

        "Project_Status":
            "Analytical prototype; reproducibility "
            "and publication review pending"
    }


    (documentation_folder / "project_metadata.json").write_text(

        json.dumps(project_metadata, indent=4),

        encoding="utf-8"
    )


    # STEP 7: Create preliminary project documentation

    checkpoint_readme = """
    # Semiconductor Competitive Intelligence

    Independent financial and economic analytics project
    covering Applied Materials, KLA and Lam Research.

    ## Directory structure

    - database: Integrated SQLite analytical database.
    - analytical_exports: Financial and statistical CSV files.
    - dashboard: Standalone interactive HTML dashboard.
    - source_data: Original public data snapshots.
    - documentation: Data inventory and environment metadata.

    ## Data sources

    SEC EDGAR Company Facts API
    Federal Reserve Economic Data (FRED)

    ## Methodological limitations

    This is a retrospective analytical prototype.

    Missing financial observations remain unavailable.
    Some financial metrics are reconstructed provisionally.
    Corporate reporting periods do not align exactly.
    Capital expenditure definitions differ.
    Economic correlations do not establish causality
    or validated predictive performance.
    Historical economic publication vintages have not
    been reconstructed.

    The original Colab notebook must be saved separately.
    The current package preserves analytical outputs but
    does not yet constitute a fully reproducible pipeline.
    """

    (portfolio_root / "README_CHECKPOINT.md").write_text(

        checkpoint_readme,

        encoding="utf-8"
    )


    # STEP 8: Close integrated database before archiving

    integrated_conn.commit()

    integrated_conn.close()


    # STEP 9: Generate file integrity manifest

    file_manifest = []

    for file in sorted(portfolio_root.rglob("*")):

        if file.is_file():

            file_manifest.append({

                "File": str(
                    file.relative_to(portfolio_root)
                ),

                "Bytes": file.stat().st_size,

                "SHA256": hashlib.sha256(
                    file.read_bytes()
                ).hexdigest()
            })

    file_manifest_df = pd.DataFrame(
        file_manifest
    )

    file_manifest_df.to_csv(

        documentation_folder / "file_integrity_manifest.csv",

        index=False
    )


    # STEP 10: Verify archived project components

    assert integrated_db_path.exists()

    assert (dashboard_folder / "index.html").exists()

    assert len(file_manifest_df) > 0


    # STEP 11: Create downloadable ZIP archive

    portfolio_zip_path = shutil.make_archive(

        str(portfolio_root),

        "zip",

        root_dir=portfolio_root.parent,

        base_dir=portfolio_root.name
    )

    assert Path(portfolio_zip_path).exists()


    # STEP 12: Final preservation summary

    print("\nPORTFOLIO BACKUP SUMMARY")
    print("=" * 60)

    print("Files catalogued:", len(file_manifest_df))

    print("Analytical tables exported:",
          len(analytical_tables))

    print(
        "Source files copied:",

        source_copy_log_df["Status"]
        .eq("COPIED").sum()
    )

    print(
        "Missing source files:",

        source_copy_log_df["Status"]
        .eq("NOT_FOUND").sum()
    )

    print(
        "ZIP size (MB):",

        round(
            Path(portfolio_zip_path).stat().st_size / 1e6,
            2
        )
    )

    print("ZIP location:", portfolio_zip_path)

    print("\nDashboard preservation: PASS")

    print("Database preservation: PASS")

    print("File integrity manifest: CREATED")

    print("Portfolio archive generation: PASS")

    print("\nPHASE 12B: COMPLETE")

    return {'executive_intelligence_df': executive_intelligence_df, 'integrated_db_path': integrated_db_path, 'portfolio_root': portfolio_root, 'portfolio_zip_path': portfolio_zip_path}
