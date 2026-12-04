"""Reproducible snapshot stage, adapted from original notebook cells 35."""
from .common import display

def run(annual_reconciliation_v2_df, canonical_audit_df, canonical_financial_df, financial_raw_df, fiscal_calendar_df, harmonization_df, pd, quarter_keys, quarterly_final_review_df, work_dir):
    # Original notebook cell 35
    # PHASE 8A: SEMICONDUCTOR SQL DATABASE DEVELOPMENT

    import sqlite3
    from pathlib import Path
    from uuid import uuid4


    # STEP 1: Protect our latest financial dataset

    sql_source_backup_df = quarterly_final_review_df.copy(
        deep=True
    )

    assert len(sql_source_backup_df) == 1725

    assert sql_source_backup_df["Value"].notna().sum() == 1638


    # STEP 2: Construct wide-format analytical table

    quarterly_final_wide_v2_df = (
        sql_source_backup_df
        .pivot(
            index=quarter_keys,
            columns="Financial_Metric",
            values="Value"
        )
        .reset_index()
    )

    quarterly_final_wide_v2_df.columns.name = None

    quarterly_final_wide_v2_df = (
        quarterly_final_wide_v2_df
        .sort_values(["Ticker", "Quarter_End"])
        .reset_index(drop=True)
    )

    assert len(quarterly_final_wide_v2_df) == 115


    # STEP 3: Create company reference table

    companies_v2_df = pd.DataFrame([
        {
            "Ticker": "LRCX",
            "Company": "Lam Research",
            "CIK": 707549
        },
        {
            "Ticker": "AMAT",
            "Company": "Applied Materials",
            "CIK": 6951
        },
        {
            "Ticker": "KLAC",
            "Company": "KLA Corporation",
            "CIK": 319201
        }
    ])


    # STEP 4: Create a new SQLite database
    # Unique filename prevents accidental overwriting

    db_path_v2 = Path(
        str(work_dir / "semiconductor_intelligence_")
        + uuid4().hex[:8]
        + ".db"
    )

    conn_v2 = sqlite3.connect(str(db_path_v2))


    # STEP 5: Define relational database tables

    database_tables_v2 = {

        "companies": companies_v2_df,

        "fiscal_calendar": fiscal_calendar_df,

        "quarterly_financials": quarterly_final_wide_v2_df,

        "quarterly_lineage": sql_source_backup_df,

        "annual_reconciliation": annual_reconciliation_v2_df,

        "raw_disclosures": financial_raw_df.assign(
            Source_Row_ID=financial_raw_df.index
        ),

        "source_disclosures": harmonization_df,

        "canonical_observations": canonical_financial_df,

        "disclosure_audit": canonical_audit_df
    }


    # STEP 6: Load financial data into SQLite

    for table_name, dataframe in database_tables_v2.items():

        dataframe.to_sql(
            table_name,
            conn_v2,
            if_exists="fail",
            index=False
        )

        print(
            f"Table created: {table_name} "
            f"| Rows: {len(dataframe):,}"
        )


    # STEP 7: Create SQL database indexes

    conn_v2.executescript("""

    CREATE UNIQUE INDEX idx_company_ticker
    ON companies (Ticker);

    CREATE UNIQUE INDEX idx_company_quarter
    ON quarterly_financials (
        Ticker,
        Fiscal_Year,
        Fiscal_Quarter
    );

    CREATE UNIQUE INDEX idx_quarter_metric
    ON quarterly_lineage (
        Ticker,
        Fiscal_Year,
        Fiscal_Quarter,
        Financial_Metric
    );

    CREATE UNIQUE INDEX idx_canonical_observation
    ON canonical_observations (
        Observation_ID
    );

    CREATE UNIQUE INDEX idx_raw_source_row
    ON raw_disclosures (
        Source_Row_ID
    );

    CREATE INDEX idx_company_dates
    ON quarterly_financials (
        Ticker,
        Quarter_End
    );

    CREATE INDEX idx_source_observation
    ON source_disclosures (
        Observation_ID
    );

    CREATE INDEX idx_metric_lineage
    ON quarterly_lineage (
        Financial_Metric,
        Ticker
    );

    """)

    conn_v2.commit()


    # STEP 8: Verify database structural integrity

    integrity_v2 = conn_v2.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    assert integrity_v2 == "ok"


    # STEP 9: Verify SQL table record counts

    database_audit_v2 = []

    for name, dataframe in database_tables_v2.items():

        actual = conn_v2.execute(
            f'SELECT COUNT(*) FROM "{name}"'
        ).fetchone()[0]

        expected = len(dataframe)

        assert actual == expected

        database_audit_v2.append({
            "Table": name,
            "Expected_Rows": expected,
            "Actual_Rows": actual,
            "Status": "PASS"
        })

    database_audit_v2_df = pd.DataFrame(
        database_audit_v2
    )


    # STEP 10: Validate company relationships

    orphan_companies = conn_v2.execute("""

    SELECT COUNT(*)

    FROM quarterly_financials AS q

    LEFT JOIN companies AS c
        ON q.Ticker = c.Ticker

    WHERE c.Ticker IS NULL

    """).fetchone()[0]

    assert orphan_companies == 0


    # STEP 11: Validate quarterly lineage relationships

    orphan_lineage = conn_v2.execute("""

    SELECT COUNT(*)

    FROM quarterly_lineage AS l

    LEFT JOIN quarterly_financials AS q
        ON l.Ticker = q.Ticker
        AND l.Fiscal_Year = q.Fiscal_Year
        AND l.Fiscal_Quarter = q.Fiscal_Quarter

    WHERE q.Ticker IS NULL

    """).fetchone()[0]

    assert orphan_lineage == 0


    # STEP 12: Verify populated financial records

    sql_populated = conn_v2.execute("""

    SELECT COUNT(Value)
    FROM quarterly_lineage

    """).fetchone()[0]

    assert sql_populated == 1638


    # STEP 13: Confirm original dataset preservation

    assert quarterly_final_review_df.equals(
        sql_source_backup_df
    )


    # STEP 14: Database summary

    print("\nDATABASE VALIDATION SUMMARY")
    print("=" * 60)

    display(database_audit_v2_df)

    print("Database integrity:", integrity_v2)

    print("Total SQL tables:", len(database_tables_v2))

    print("Total stored records:",
          database_audit_v2_df["Actual_Rows"].sum())

    print("Populated financial values:", sql_populated)

    print("Orphan company records:", orphan_companies)

    print("Orphan lineage records:", orphan_lineage)

    print("Original dataset preservation: PASS")

    print("Database size (MB):",
          round(db_path_v2.stat().st_size / 1e6, 2))

    print("Database location:", db_path_v2)

    print("\nPHASE 8A: SQL DATABASE DEVELOPMENT COMPLETE")

    return {'conn_v2': conn_v2}
