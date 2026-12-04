"""Reproducible snapshot stage, adapted from original notebook cells 1, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34."""
from .common import display

def run(source_dir):
    # Original notebook cell 1
    import pandas as pd
    import numpy as np
    import json
    import sqlite3
    import matplotlib.pyplot as plt

    print("Development environment successfully initialized!")
    print("Pandas version:", pd.__version__)
    print("NumPy version:", np.__version__)
    print("SQLite version:", sqlite3.sqlite_version)

    # Original notebook cell 6
    # PHASE 3: RAW DATA INTEGRITY VALIDATION

    import json
    import hashlib
    import pandas as pd
    from pathlib import Path

    expected_companies = {
        "LRCX": 707549,
        "AMAT": 6951,
        "KLAC": 319201
    }

    company_data = {}
    validation_results = []

    for ticker, expected_cik in expected_companies.items():

        file_path = Path(
            str(source_dir / f"{ticker}_CompanyFacts.json")
        )

        try:

            # Control 1: Verify file existence
            if not file_path.exists():
                raise FileNotFoundError(file_path.name)

            # Control 2: Parse JSON data
            with file_path.open(encoding="utf-8-sig") as file:
                data = json.load(file)

            # Control 3: Verify corporate identity
            cik_valid = int(data.get("cik", -1)) == expected_cik

            # Control 4: Identify financial reporting tags
            gaap_facts = data.get("facts", {}).get("us-gaap", {})

            # Control 5: Count observations and identify dates
            observations = []

            for fact in gaap_facts.values():
                for records in fact.get("units", {}).values():
                    observations.extend(records)

            dates = [
                obs["end"]
                for obs in observations
                if obs.get("end")
            ]

            # Control 6: Generate digital fingerprint
            file_hash = hashlib.sha256(
                file_path.read_bytes()
            ).hexdigest()

            # Control 7: Determine validation status
            status = (
                "PASS"
                if cik_valid and gaap_facts and dates
                else "FAIL"
            )

            if status == "PASS":
                company_data[ticker] = data

            validation_results.append({
                "Ticker": ticker,
                "Company": data.get("entityName"),
                "CIK": data.get("cik"),
                "File Size (MB)": round(
                    file_path.stat().st_size / 1e6, 2
                ),
                "GAAP Tags": len(gaap_facts),
                "Observations": len(observations),
                "Earliest Period End": min(dates) if dates else None,
                "Latest Period End": max(dates) if dates else None,
                "CIK Verified": cik_valid,
                "SHA256": file_hash,
                "Status": status
            })

        except Exception as error:

            validation_results.append({
                "Ticker": ticker,
                "Status": "FAIL",
                "Error": str(error)
            })

    validation_df = pd.DataFrame(validation_results)

    display(validation_df)

    print("\nVALIDATION SUMMARY")
    print("=" * 50)
    print(f"Companies expected: {len(expected_companies)}")
    print(f"Companies validated: {len(company_data)}")
    print(f"Companies failed: {3 - len(company_data)}")
    print("=" * 50)


    # Original notebook cell 7
    # PHASE 4A: XBRL FINANCIAL METRIC MAPPING

    metric_mapping = {
        "Revenue": [
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "Revenues",
            "SalesRevenueNet"
        ],

        "Cost_of_Revenue": [
            "CostOfRevenue",
            "CostOfGoodsAndServicesSold",
            "CostOfGoodsSold"
        ],

        "Gross_Profit": [
            "GrossProfit"
        ],

        "Operating_Income": [
            "OperatingIncomeLoss"
        ],

        "Net_Income": [
            "NetIncomeLoss",
            "ProfitLoss"
        ],

        "R_and_D": [
            "ResearchAndDevelopmentExpense"
        ],

        "SG_and_A": [
            "SellingGeneralAndAdministrativeExpense"
        ],

        "Total_Assets": [
            "Assets"
        ],

        "Current_Assets": [
            "AssetsCurrent"
        ],

        "Current_Liabilities": [
            "LiabilitiesCurrent"
        ],

        "Inventory": [
            "InventoryNet"
        ],

        "Shareholders_Equity": [
            "StockholdersEquity"
        ],

        "Cash": [
            "CashAndCashEquivalentsAtCarryingValue"
        ],

        "Operating_Cash_Flow": [
            "NetCashProvidedByUsedInOperatingActivities"
        ],

        "Capital_Expenditure": [
            "PaymentsToAcquirePropertyPlantAndEquipment"
        ]
    }

    mapping_results = []

    for ticker, data in company_data.items():

        gaap_facts = data["facts"]["us-gaap"]

        for metric, candidate_tags in metric_mapping.items():

            available_tags = [
                tag for tag in candidate_tags
                if tag in gaap_facts
                and gaap_facts[tag].get("units", {}).get("USD")
            ]

            mapping_results.append({
                "Ticker": ticker,
                "Financial_Metric": metric,
                "Available_Tags": ", ".join(available_tags),
                "Number_of_Tags": len(available_tags),
                "Status": "FOUND" if available_tags else "REVIEW"
            })

    mapping_df = pd.DataFrame(mapping_results)

    display(mapping_df)

    print("\nMETRIC MAPPING SUMMARY")

    display(pd.crosstab(
        mapping_df["Ticker"],
        mapping_df["Status"]
    ))

    print("\nTotal metric-company combinations:",
          len(mapping_df))


    # Original notebook cell 8
    # PHASE 4B: FINANCIAL MAPPING EXCEPTION INVESTIGATION

    exceptions_df = mapping_df[
        mapping_df["Status"] == "REVIEW"
    ].copy()

    print("FINANCIAL MAPPING EXCEPTIONS")
    print("=" * 60)

    display(exceptions_df)

    print("\nTotal unresolved exceptions:",
          len(exceptions_df))

    for _, row in exceptions_df.iterrows():

        ticker = row["Ticker"]
        metric = row["Financial_Metric"]

        print("\nCompany:", ticker)
        print("Missing financial metric:", metric)
        print("Original candidate tags:")

        for tag in metric_mapping[metric]:
            print("-", tag)


    # Original notebook cell 9
    # PHASE 4C: ALTERNATIVE CAPEX TAG INVESTIGATION

    lam_facts = company_data["LRCX"]["facts"]["us-gaap"]

    candidate_results = []

    for tag, fact in lam_facts.items():

        if "PaymentsToAcquire" in tag:

            records = fact.get("units", {}).get("USD", [])

            if records:

                dates = [
                    record["end"]
                    for record in records
                    if record.get("end")
                ]

                candidate_results.append({
                    "XBRL_Tag": tag,
                    "Label": fact.get("label"),
                    "Observations": len(records),
                    "Earliest_Date": min(dates) if dates else None,
                    "Latest_Date": max(dates) if dates else None
                })

    capex_candidates_df = pd.DataFrame(candidate_results)

    print("POTENTIAL CAPITAL EXPENDITURE TAGS")
    display(capex_candidates_df)

    # Original notebook cell 10
    # PHASE 4D: CAPEX SOURCE RECONCILIATION

    candidate_tag = "PaymentsToAcquireProductiveAssets"

    expected_value = 966405000

    records = (
        lam_facts
        .get(candidate_tag, {})
        .get("units", {})
        .get("USD", [])
    )

    capex_check_df = pd.DataFrame([
        record for record in records
        if record.get("start") == "2025-06-30"
        and record.get("end") == "2026-06-28"
        and record.get("form") == "10-K"
        and record.get("accn") == "0000707549-26-000037"
    ])

    if not capex_check_df.empty:

        capex_check_df["Expected_Value"] = expected_value

        capex_check_df["Difference"] = (
            capex_check_df["val"] - expected_value
        )

        capex_check_df["Validation"] = np.where(
            capex_check_df["Difference"] == 0,
            "PASS",
            "FAIL"
        )

        display(capex_check_df)

    else:
        print("No matching annual observation found.")

        print("Further investigation required.")

    # Original notebook cell 11
    # PHASE 4E: COMPANY-SPECIFIC MAPPING CORRECTION

    # Confirm that the reconciliation passed
    assert not capex_check_df.empty
    assert capex_check_df["Validation"].eq("PASS").all()

    # Preserve original mapping for audit purposes
    original_mapping_df = mapping_df.copy()

    # Establish company-specific mapping rules
    company_overrides = {
        ("LRCX", "Capital_Expenditure"): [
            "PaymentsToAcquireProductiveAssets"
        ]
    }

    def get_candidate_tags(ticker, metric):

        return company_overrides.get(
            (ticker, metric),
            metric_mapping[metric]
        )

    # Rebuild mapping results
    mapping_results = []

    for ticker, data in company_data.items():

        gaap_facts = data["facts"]["us-gaap"]

        for metric in metric_mapping:

            candidate_tags = get_candidate_tags(
                ticker, metric
            )

            available_tags = [
                tag for tag in candidate_tags
                if tag in gaap_facts
                and gaap_facts[tag].get("units", {}).get("USD")
            ]

            mapping_results.append({
                "Ticker": ticker,
                "Financial_Metric": metric,
                "Available_Tags": ", ".join(available_tags),
                "Number_of_Tags": len(available_tags),
                "Status": "FOUND" if available_tags else "REVIEW"
            })

    mapping_df = pd.DataFrame(mapping_results)

    found = mapping_df["Status"].eq("FOUND").sum()
    total = len(mapping_df)

    print("UPDATED FINANCIAL METRIC MAPPING")

    display(pd.crosstab(
        mapping_df["Ticker"],
        mapping_df["Status"]
    ))

    print(f"\nMetrics mapped: {found}/{total}")
    print(f"Mapping coverage: {found/total:.2%}")
    print(f"Remaining exceptions: {total-found}")

    display(mapping_df[
        mapping_df["Financial_Metric"] == "Capital_Expenditure"
    ])

    # Original notebook cell 12
    # PHASE 5A: HISTORICAL FINANCIAL DATA EXTRACTION

    extracted_records = []

    for ticker, data in company_data.items():

        gaap_facts = data["facts"]["us-gaap"]

        for metric in metric_mapping:

            candidate_tags = get_candidate_tags(
                ticker, metric
            )

            for priority, tag in enumerate(candidate_tags):

                fact = gaap_facts.get(tag, {})

                records = fact.get(
                    "units", {}
                ).get("USD", [])

                for record in records:

                    extracted_records.append({
                        "Ticker": ticker,
                        "Company": data.get("entityName"),
                        "CIK": data.get("cik"),
                        "Financial_Metric": metric,
                        "XBRL_Tag": tag,
                        "XBRL_Label": fact.get("label"),
                        "Tag_Priority": priority + 1,
                        "Value": record.get("val"),
                        "Unit": "USD",
                        "Start_Date": record.get("start"),
                        "End_Date": record.get("end"),
                        "Fiscal_Year": record.get("fy"),
                        "Fiscal_Period": record.get("fp"),
                        "Filing_Form": record.get("form"),
                        "Filing_Date": record.get("filed"),
                        "Accession_Number": record.get("accn"),
                        "SEC_Frame": record.get("frame")
                    })

    financial_raw_df = pd.DataFrame(extracted_records)

    print("FINANCIAL DATA EXTRACTION SUMMARY")
    print("=" * 55)

    print("Total extracted observations:",
          len(financial_raw_df))

    print("Companies:",
          financial_raw_df["Ticker"].nunique())

    print("Financial variables:",
          financial_raw_df["Financial_Metric"].nunique())

    print("DataFrame dimensions:",
          financial_raw_df.shape)

    print("\nSAMPLE FINANCIAL RECORDS")

    display(financial_raw_df.head(10))

    print("\nOBSERVATIONS BY COMPANY AND METRIC")

    coverage_df = pd.crosstab(
        financial_raw_df["Financial_Metric"],
        financial_raw_df["Ticker"]
    )

    display(coverage_df)


    # Original notebook cell 13
    # PHASE 5B: DATE NORMALIZATION AND PERIOD CLASSIFICATION

    financial_df = financial_raw_df.copy()

    # Preserve original row identifiers for traceability
    financial_df["Source_Row_ID"] = financial_df.index

    # Record whether a start date was originally supplied
    financial_df["Start_Date_Supplied"] = (
        financial_df["Start_Date"].notna()
    )

    # Convert dates into pandas datetime objects
    date_columns = [
        "Start_Date",
        "End_Date",
        "Filing_Date"
    ]

    for column in date_columns:

        financial_df[column] = pd.to_datetime(
            financial_df[column],
            errors="coerce"
        )

    # Convert reported financial values into numeric format
    financial_df["Value"] = pd.to_numeric(
        financial_df["Value"],
        errors="coerce"
    )

    # Calculate reporting-period duration in days
    financial_df["Duration_Days"] = (
        financial_df["End_Date"]
        - financial_df["Start_Date"]
    ).dt.days + 1

    # Define point-in-time balance sheet metrics
    stock_metrics = [
        "Total_Assets",
        "Current_Assets",
        "Current_Liabilities",
        "Inventory",
        "Shareholders_Equity",
        "Cash"
    ]

    # Classify reporting periods
    def classify_period(row):

        if pd.isna(row["End_Date"]):
            return "REVIEW"

        if row["Financial_Metric"] in stock_metrics:

            if not row["Start_Date_Supplied"]:
                return "Point_in_Time"

            return "REVIEW"

        days = row["Duration_Days"]

        if pd.isna(days):
            return "REVIEW"

        if 75 <= days <= 110:
            return "Quarterly"

        elif 165 <= days <= 205:
            return "Six_Months"

        elif 250 <= days <= 300:
            return "Nine_Months"

        elif 350 <= days <= 380:
            return "Annual"

        else:
            return "REVIEW"

    financial_df["Period_Type"] = financial_df.apply(
        classify_period,
        axis=1
    )

    print("REPORTING PERIOD CLASSIFICATION")
    print("=" * 55)

    period_summary = pd.crosstab(
        financial_df["Period_Type"],
        financial_df["Ticker"]
    )

    display(period_summary)

    print("\nTotal observations:", len(financial_df))

    print(
        "Observations requiring review:",
        financial_df["Period_Type"].eq("REVIEW").sum()
    )

    print("\nSAMPLE CLASSIFIED RECORDS")

    display(financial_df[[
        "Ticker",
        "Financial_Metric",
        "Value",
        "Start_Date",
        "End_Date",
        "Duration_Days",
        "Period_Type"
    ]].head(15))


    # Original notebook cell 14
    # PHASE 5C: DUPLICATE AND CONFLICTING DISCLOSURE AUDIT

    # Research cutoff and historical preparation window
    analysis_cutoff = pd.Timestamp("2026-12-03")

    # Retain 2017 as a buffer for growth calculations
    research_start = pd.Timestamp("2017-01-01")

    research_df = financial_df[
        financial_df["End_Date"].between(
            research_start,
            analysis_cutoff
        )
        & financial_df["Filing_Date"].le(analysis_cutoff)
        & financial_df["Value"].notna()
        & financial_df["Period_Type"].ne("REVIEW")
        & financial_df["Filing_Form"].isin([
            "10-K", "10-Q", "10-K/A", "10-Q/A"
        ])
    ].copy()

    # Define the identity of a financial observation
    observation_keys = [
        "Ticker",
        "Financial_Metric",
        "XBRL_Tag",
        "Unit",
        "Start_Date",
        "End_Date"
    ]

    # Group repeated disclosures of the same observation
    disclosure_audit_df = (
        research_df
        .groupby(observation_keys, dropna=False)
        .agg(
            Disclosure_Count=("Value", "size"),
            Unique_Values=("Value", "nunique"),
            Minimum_Value=("Value", "min"),
            Maximum_Value=("Value", "max"),
            First_Filing=("Filing_Date", "min"),
            Latest_Filing=("Filing_Date", "max")
        )
        .reset_index()
    )

    # Classify disclosure consistency
    disclosure_audit_df["Audit_Status"] = np.select(
        [
            disclosure_audit_df["Unique_Values"] > 1,
            disclosure_audit_df["Disclosure_Count"] > 1
        ],
        [
            "VALUE_CONFLICT",
            "REPEATED_DISCLOSURE"
        ],
        default="UNIQUE"
    )

    disclosure_audit_df["Value_Difference"] = (
        disclosure_audit_df["Maximum_Value"]
        - disclosure_audit_df["Minimum_Value"]
    )

    print("DISCLOSURE AUDIT SUMMARY")
    print("=" * 55)

    print("Original extracted records:",
          len(financial_raw_df))

    print("Records within research scope:",
          len(research_df))

    print("Distinct observation groups:",
          len(disclosure_audit_df))

    print("\nAUDIT RESULTS BY COMPANY")

    display(pd.crosstab(
        disclosure_audit_df["Ticker"],
        disclosure_audit_df["Audit_Status"]
    ))

    # Identify observations with conflicting reported values
    conflicts_df = disclosure_audit_df[
        disclosure_audit_df["Audit_Status"]
        == "VALUE_CONFLICT"
    ].copy()

    print("\nConflicting observation groups:",
          len(conflicts_df))

    display(
        conflicts_df.sort_values(
            "Value_Difference",
            ascending=False
        ).head(10)
    )


    # Original notebook cell 15
    # PHASE 5D: CROSS-TAG HARMONIZATION AND CONFLICT AUDIT

    # Define the standardized financial observation
    canonical_keys = [
        "Ticker",
        "Financial_Metric",
        "Unit",
        "Start_Date",
        "End_Date"
    ]

    # Preserve the full disclosure history
    harmonization_df = research_df.copy()

    # Assign a group identifier across alternative XBRL tags
    harmonization_df["Observation_ID"] = (
        harmonization_df
        .groupby(canonical_keys, dropna=False)
        .ngroup()
    )

    # Audit all observations across alternative tags
    canonical_audit_df = (
        harmonization_df
        .groupby(canonical_keys, dropna=False)
        .agg(
            Observation_ID=("Observation_ID", "first"),
            Disclosure_Count=("Value", "size"),
            Unique_Values=("Value", "nunique"),
            Unique_Tags=("XBRL_Tag", "nunique"),
            Minimum_Value=("Value", "min"),
            Maximum_Value=("Value", "max"),
            First_Filing=("Filing_Date", "min"),
            Latest_Filing=("Filing_Date", "max")
        )
        .reset_index()
    )

    # Quantify discrepancies
    canonical_audit_df["Value_Difference"] = (
        canonical_audit_df["Maximum_Value"]
        - canonical_audit_df["Minimum_Value"]
    )

    canonical_audit_df["Audit_Status"] = np.select(
        [
            canonical_audit_df["Unique_Values"] > 1,
            canonical_audit_df["Unique_Tags"] > 1,
            canonical_audit_df["Disclosure_Count"] > 1
        ],
        [
            "VALUE_CONFLICT",
            "CONSISTENT_ALTERNATIVE_TAGS",
            "REPEATED_DISCLOSURE"
        ],
        default="UNIQUE"
    )

    print("CROSS-TAG HARMONIZATION SUMMARY")
    print("=" * 60)

    display(pd.crosstab(
        canonical_audit_df["Ticker"],
        canonical_audit_df["Audit_Status"]
    ))

    # Isolate conflicting financial observations
    canonical_conflicts_df = canonical_audit_df[
        canonical_audit_df["Audit_Status"]
        == "VALUE_CONFLICT"
    ].copy()

    # Calculate percentage discrepancy
    canonical_conflicts_df["Difference_Pct"] = (
        canonical_conflicts_df["Value_Difference"]
        / canonical_conflicts_df["Maximum_Value"]
          .abs().replace(0, np.nan)
        * 100
    )

    print("\nTotal standardized observation groups:",
          len(canonical_audit_df))

    print("Conflicting observation groups:",
          len(canonical_conflicts_df))

    print("\nLARGEST FINANCIAL DISCREPANCIES")

    display(
        canonical_conflicts_df.sort_values(
            "Value_Difference",
            ascending=False
        ).head(15)
    )


    # Original notebook cell 16
    # PHASE 5E: AMAT FY2018 REVENUE RESTATEMENT CASE STUDY

    amat_restatement_df = harmonization_df[
        (harmonization_df["Ticker"] == "AMAT")
        & (harmonization_df["Financial_Metric"] == "Revenue")
        & (harmonization_df["Start_Date"] == "2017-10-30")
        & (harmonization_df["End_Date"] == "2018-10-28")
    ].copy()

    amat_restatement_df = (
        amat_restatement_df.sort_values("Filing_Date")
    )

    print("APPLIED MATERIALS FY2018 REVENUE HISTORY")

    display(amat_restatement_df[[
        "XBRL_Tag",
        "Value",
        "Filing_Date",
        "Filing_Form",
        "Accession_Number"
    ]])

    # Independent benchmarks from FY2019 Form 10-K
    original_revenue = 17253000000
    restated_revenue = 16705000000

    adjustment = restated_revenue - original_revenue

    adjustment_pct = (
        adjustment / original_revenue * 100
    )

    # Verify whether both values exist in the SEC dataset
    original_found = (
        amat_restatement_df["Value"]
        .eq(original_revenue).any()
    )

    restated_found = (
        amat_restatement_df["Value"]
        .eq(restated_revenue).any()
    )

    print("\nRECONCILIATION RESULTS")
    print("=" * 60)

    print(f"Original revenue: ${original_revenue:,.0f}")
    print(f"Restated revenue: ${restated_revenue:,.0f}")
    print(f"Accounting adjustment: ${adjustment:,.0f}")
    print(f"Percentage adjustment: {adjustment_pct:.2f}%")

    print("Original value verified:", original_found)
    print("Restated value verified:", restated_found)

    if original_found and restated_found:
        print("Validation: PASS")
    else:
        print("Validation: REVIEW")


    # Original notebook cell 17
    # PHASE 5F: CANONICAL RECORD SELECTION

    # Attach audit classifications to source observations
    selection_df = harmonization_df.merge(
        canonical_audit_df[[
            "Observation_ID",
            "Audit_Status",
            "Unique_Values",
            "Unique_Tags"
        ]],
        on="Observation_ID",
        how="left",
        validate="many_to_one"
    )

    # STEP 1: Select non-conflicting observations

    consistent_df = selection_df[
        selection_df["Audit_Status"] != "VALUE_CONFLICT"
    ].copy()

    consistent_df = consistent_df.sort_values(
        by=[
            "Observation_ID",
            "Tag_Priority",
            "Filing_Date",
            "Source_Row_ID"
        ],
        ascending=[True, True, False, True]
    )

    canonical_consistent_df = (
        consistent_df
        .drop_duplicates(
            subset=["Observation_ID"],
            keep="first"
        )
        .copy()
    )

    canonical_consistent_df["Selection_Method"] = (
        "CONSISTENT_DISCLOSURE"
    )

    # STEP 2: Select independently reconciled AMAT revenue

    verified_restatement_df = selection_df[
        (selection_df["Ticker"] == "AMAT")
        & (selection_df["Financial_Metric"] == "Revenue")
        & (selection_df["Start_Date"] == "2017-10-30")
        & (selection_df["End_Date"] == "2018-10-28")
        & (selection_df["Value"] == 16705000000)
        & (
            selection_df["Accession_Number"]
            == "0000006951-19-000046"
        )
    ].copy()

    assert not verified_restatement_df.empty

    verified_restatement_df = (
        verified_restatement_df
        .drop_duplicates("Observation_ID")
    )

    verified_restatement_df["Selection_Method"] = (
        "SOURCE_RECONCILED_ADJUSTMENT"
    )

    # STEP 3: Combine accepted observations

    canonical_financial_df = pd.concat(
        [
            canonical_consistent_df,
            verified_restatement_df
        ],
        ignore_index=True
    )

    # STEP 4: Isolate unresolved conflicts

    accepted_ids = set(
        canonical_financial_df["Observation_ID"]
    )

    unresolved_conflicts_df = canonical_conflicts_df[
        ~canonical_conflicts_df["Observation_ID"]
        .isin(accepted_ids)
    ].copy()

    # STEP 5: Quality assurance controls

    assert canonical_financial_df[
        "Observation_ID"
    ].is_unique

    assert not set(
        unresolved_conflicts_df["Observation_ID"]
    ).intersection(accepted_ids)

    assert (
        len(canonical_financial_df)
        + len(unresolved_conflicts_df)
        == len(canonical_audit_df)
    )

    # STEP 6: Generate management summary

    print("CANONICAL RECORD SELECTION SUMMARY")
    print("=" * 60)

    print("Total standardized groups:",
          len(canonical_audit_df))

    print("Non-conflicting groups:",
          len(canonical_consistent_df))

    print("Source-reconciled conflicts:",
          len(verified_restatement_df))

    print("Provisionally accepted records:",
          len(canonical_financial_df))

    print("Unresolved conflicts:",
          len(unresolved_conflicts_df))

    print(
        f"Acceptance coverage: "
        f"{len(canonical_financial_df)/len(canonical_audit_df):.2%}"
    )

    print("\nQUALITY ASSURANCE: PASS")

    print("\nACCEPTED RECORDS BY COMPANY")

    display(pd.crosstab(
        canonical_financial_df["Ticker"],
        canonical_financial_df["Selection_Method"]
    ))

    print("\nUNRESOLVED CONFLICTS BY COMPANY AND METRIC")

    display(pd.crosstab(
        unresolved_conflicts_df["Financial_Metric"],
        unresolved_conflicts_df["Ticker"]
    ))


    # Original notebook cell 18
    # PHASE 6A: COMPANY-SPECIFIC FISCAL CALENDAR CONSTRUCTION

    # Revenue reporting dates provide fiscal calendar anchors.
    # Conflicting revenue amounts do not automatically invalidate
    # their reporting dates, but ambiguous dates require review.

    revenue_dates_df = harmonization_df[
        harmonization_df["Financial_Metric"].eq("Revenue")
        & harmonization_df["Start_Date"].notna()
        & harmonization_df["End_Date"].notna()
    ].copy()

    quarter_types = {
        1: "Quarterly",
        2: "Six_Months",
        3: "Nine_Months",
        4: "Annual"
    }

    calendar_records = []
    calendar_exceptions = []

    for ticker, group in revenue_dates_df.groupby("Ticker"):

        # Identify fiscal-year starting dates
        annual = group[
            group["Period_Type"].eq("Annual")
        ]

        cumulative = group[
            group["Period_Type"].isin([
                "Annual", "Six_Months", "Nine_Months"
            ])
        ]

        fiscal_starts = set(cumulative["Start_Date"])

        # Include the fiscal year following each completed year
        fiscal_starts.update(
            annual["End_Date"] + pd.Timedelta(days=1)
        )

        fiscal_starts = sorted(
            date for date in fiscal_starts
            if date <= group["End_Date"].max()
        )

        for fiscal_start in fiscal_starts:

            year_records = group[
                group["Start_Date"].eq(fiscal_start)
            ]

            annual_ends = sorted(
                year_records.loc[
                    year_records["Period_Type"].eq("Annual"),
                    "End_Date"
                ].unique()
            )

            if len(annual_ends) > 1:

                calendar_exceptions.append({
                    "Ticker": ticker,
                    "Fiscal_Start": fiscal_start,
                    "Issue": "AMBIGUOUS_ANNUAL_END"
                })

                continue

            if len(annual_ends) == 1:

                fiscal_year = pd.Timestamp(
                    annual_ends[0]
                ).year

                year_status = "Annual_End_Observed"

            else:

                fiscal_year = (
                    fiscal_start + pd.Timedelta(days=364)
                ).year

                year_status = "Fiscal_Year_Inferred"

            quarter_ends = {}

            # Identify the end date of each fiscal quarter
            for quarter, period_type in quarter_types.items():

                dates = sorted(
                    year_records.loc[
                        year_records["Period_Type"].eq(
                            period_type
                        ),
                        "End_Date"
                    ].unique()
                )

                if len(dates) == 1:

                    quarter_ends[quarter] = pd.Timestamp(
                        dates[0]
                    )

                elif len(dates) > 1:

                    calendar_exceptions.append({
                        "Ticker": ticker,
                        "Fiscal_Start": fiscal_start,
                        "Quarter": quarter,
                        "Issue": "AMBIGUOUS_QUARTER_END"
                    })

            # Construct standalone quarter boundaries
            for quarter, quarter_end in quarter_ends.items():

                if quarter == 1:

                    quarter_start = fiscal_start

                elif quarter - 1 in quarter_ends:

                    quarter_start = (
                        quarter_ends[quarter - 1]
                        + pd.Timedelta(days=1)
                    )

                else:

                    calendar_exceptions.append({
                        "Ticker": ticker,
                        "Fiscal_Start": fiscal_start,
                        "Quarter": quarter,
                        "Issue": "MISSING_PREVIOUS_BOUNDARY"
                    })

                    continue

                duration = (
                    quarter_end - quarter_start
                ).days + 1

                if not 75 <= duration <= 110:

                    calendar_exceptions.append({
                        "Ticker": ticker,
                        "Fiscal_Start": fiscal_start,
                        "Quarter": quarter,
                        "Issue": "UNEXPECTED_QUARTER_DURATION"
                    })

                    continue

                calendar_records.append({
                    "Ticker": ticker,
                    "Fiscal_Year": fiscal_year,
                    "Fiscal_Quarter": quarter,
                    "Fiscal_Year_Start": fiscal_start,
                    "Quarter_Start": quarter_start,
                    "Quarter_End": quarter_end,
                    "Quarter_Duration_Days": duration,
                    "Calendar_Quarter": str(
                        quarter_end.to_period("Q")
                    ),
                    "Year_Label_Status": year_status
                })

    fiscal_calendar_df = pd.DataFrame(
        calendar_records
    ).sort_values([
        "Ticker", "Quarter_End"
    ]).reset_index(drop=True)

    calendar_exceptions_df = pd.DataFrame(
        calendar_exceptions
    )

    print("FISCAL CALENDAR CONSTRUCTION SUMMARY")
    print("=" * 60)

    print("Total fiscal quarters identified:",
          len(fiscal_calendar_df))

    print("Calendar exceptions:",
          len(calendar_exceptions_df))

    print("\nQUARTER COVERAGE BY COMPANY")

    display(
        fiscal_calendar_df.groupby("Ticker").agg(
            Quarters=("Quarter_End", "size"),
            Earliest_Quarter=("Quarter_End", "min"),
            Latest_Quarter=("Quarter_End", "max"),
            Shortest_Quarter=("Quarter_Duration_Days", "min"),
            Longest_Quarter=("Quarter_Duration_Days", "max")
        )
    )

    print("\nLATEST FISCAL QUARTERS")

    display(
        fiscal_calendar_df.groupby("Ticker")
        .tail(5)
    )

    print("\nCALENDAR EXCEPTIONS")

    display(calendar_exceptions_df)

    # Quality assurance: prevent duplicate fiscal quarters
    assert not fiscal_calendar_df.duplicated([
        "Ticker", "Fiscal_Year", "Fiscal_Quarter"
    ]).any()

    assert not fiscal_calendar_df.duplicated([
        "Ticker", "Quarter_End"
    ]).any()

    print("\nCALENDAR UNIQUENESS TESTS: PASS")


    # Original notebook cell 19
    # PHASE 6B: STANDALONE QUARTERLY FINANCIAL NORMALIZATION

    # Standardize observation lookup keys
    def make_key(ticker, metric, start, end):

        start = None if pd.isna(start) else pd.Timestamp(start)

        return (
            ticker,
            metric,
            start,
            pd.Timestamp(end)
        )


    # Build a lookup of provisionally accepted observations
    accepted_lookup = {}

    for _, row in canonical_financial_df.iterrows():

        key = make_key(
            row["Ticker"],
            row["Financial_Metric"],
            row["Start_Date"],
            row["End_Date"]
        )

        assert key not in accepted_lookup

        accepted_lookup[key] = row


    # Identify unresolved observations
    blocked_keys = set()

    for _, row in unresolved_conflicts_df.iterrows():

        blocked_keys.add(
            make_key(
                row["Ticker"],
                row["Financial_Metric"],
                row["Start_Date"],
                row["End_Date"]
            )
        )


    quarterly_records = []

    for _, quarter in fiscal_calendar_df.iterrows():

        ticker = quarter["Ticker"]
        q = int(quarter["Fiscal_Quarter"])

        q_start = quarter["Quarter_Start"]
        q_end = quarter["Quarter_End"]
        fy_start = quarter["Fiscal_Year_Start"]

        previous_end = q_start - pd.Timedelta(days=1)

        for metric in metric_mapping:

            is_stock = metric in stock_metrics

            value = np.nan
            derived_value = np.nan

            method = "MISSING"
            source_ids = []
            source_filings = []
            source_tags = []

            # Identify directly reported observations
            direct_key = make_key(
                ticker,
                metric,
                None if is_stock else q_start,
                q_end
            )

            direct = accepted_lookup.get(direct_key)

            # Identify cumulative observations
            current_ytd = None
            previous_ytd = None

            if not is_stock and q > 1:

                current_ytd = accepted_lookup.get(
                    make_key(
                        ticker, metric, fy_start, q_end
                    )
                )

                previous_ytd = accepted_lookup.get(
                    make_key(
                        ticker, metric, fy_start, previous_end
                    )
                )

                # Derive only from matching XBRL tags
                if (
                    current_ytd is not None
                    and previous_ytd is not None
                    and current_ytd["XBRL_Tag"]
                        == previous_ytd["XBRL_Tag"]
                ):

                    derived_value = (
                        current_ytd["Value"]
                        - previous_ytd["Value"]
                    )

            # Apply selection hierarchy
            sources = []

            if direct_key in blocked_keys:

                method = "UNRESOLVED_CONFLICT"

            elif direct is not None:

                if (
                    pd.notna(derived_value)
                    and direct["Value"] != derived_value
                ):

                    method = "RECONCILIATION_REVIEW"

                    sources = [
                        direct, current_ytd, previous_ytd
                    ]

                else:

                    value = direct["Value"]

                    method = (
                        "POINT_IN_TIME"
                        if is_stock
                        else "DIRECT_REPORTED"
                    )

                    sources = [direct]

            elif pd.notna(derived_value):

                value = derived_value

                sources = [current_ytd, previous_ytd]

                method = (
                    "DERIVED_SAME_FILING"
                    if current_ytd["Accession_Number"]
                       == previous_ytd["Accession_Number"]
                    else "DERIVED_CROSS_FILING"
                )

            elif (
                current_ytd is not None
                and previous_ytd is not None
            ):

                method = "TAG_MISMATCH_REVIEW"

                sources = [current_ytd, previous_ytd]

            # Preserve financial data lineage
            for source in sources:

                source_ids.append(
                    str(source["Observation_ID"])
                )

                source_filings.append(
                    source["Accession_Number"]
                )

                source_tags.append(
                    source["XBRL_Tag"]
                )

            availability_date = (
                max(s["Filing_Date"] for s in sources)
                if sources else pd.NaT
            )

            quarterly_records.append({
                "Ticker": ticker,
                "Fiscal_Year": quarter["Fiscal_Year"],
                "Fiscal_Quarter": q,
                "Calendar_Quarter": quarter["Calendar_Quarter"],
                "Quarter_Start": q_start,
                "Quarter_End": q_end,
                "Financial_Metric": metric,
                "Value": value,
                "Unit": "USD",
                "Selection_Method": method,
                "Source_Observation_IDs": " | ".join(source_ids),
                "Source_Filings": " | ".join(source_filings),
                "Source_Tags": " | ".join(source_tags),
                "Source_Availability_Date": availability_date
            })


    quarterly_long_df = pd.DataFrame(quarterly_records)

    # Quality assurance controls
    assert len(quarterly_long_df) == (
        len(fiscal_calendar_df) * len(metric_mapping)
    )

    assert not quarterly_long_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter",
        "Financial_Metric"
    ]).any()

    populated = quarterly_long_df["Value"].notna().sum()

    print("QUARTERLY NORMALIZATION SUMMARY")
    print("=" * 60)

    print("Potential quarterly records:",
          len(quarterly_long_df))

    print("Populated financial records:", populated)

    print("Missing or quarantined records:",
          len(quarterly_long_df) - populated)

    print(
        f"Quarterly coverage: "
        f"{populated / len(quarterly_long_df):.2%}"
    )

    print("\nRECORD SELECTION METHODS")

    display(pd.crosstab(
        quarterly_long_df["Selection_Method"],
        quarterly_long_df["Ticker"]
    ))

    print("\nLATEST LAM RESEARCH FINANCIAL RECORDS")

    display(
        quarterly_long_df[
            quarterly_long_df["Ticker"].eq("LRCX")
            & quarterly_long_df["Fiscal_Year"].eq(2027)
        ][[
            "Financial_Metric",
            "Value",
            "Selection_Method"
        ]]
    )

    print("\nSTRUCTURAL QUALITY ASSURANCE: PASS")


    # Original notebook cell 20
    # PHASE 6C: QUARTERLY ANALYTICAL DATASET

    quarter_keys = [
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter",
        "Calendar_Quarter",
        "Quarter_Start",
        "Quarter_End"
    ]

    quarterly_wide_df = (
        quarterly_long_df
        .pivot(
            index=quarter_keys,
            columns="Financial_Metric",
            values="Value"
        )
        .reset_index()
    )

    quarterly_wide_df.columns.name = None

    quarterly_wide_df = (
        quarterly_wide_df
        .sort_values(["Ticker", "Quarter_End"])
        .reset_index(drop=True)
    )

    # Preserve 2017 for historical calculations
    # Define the primary analytical research window

    analysis_df = quarterly_wide_df[
        quarterly_wide_df["Quarter_End"]
        .ge(pd.Timestamp("2018-01-01"))
    ].copy()

    print("QUARTERLY ANALYTICAL DATASET")
    print("=" * 60)

    print("Full dataset dimensions:",
          quarterly_wide_df.shape)

    print("2018-2026 dataset dimensions:",
          analysis_df.shape)

    print("\nQUARTERS BY COMPANY")

    display(
        analysis_df.groupby("Ticker").size()
        .rename("Quarters")
    )

    print("\nFINANCIAL METRIC COVERAGE (%)")

    metric_coverage_df = (
        analysis_df
        .groupby("Ticker")[list(metric_mapping)]
        .agg(lambda x: x.notna().mean() * 100)
        .round(2)
        .T
    )

    display(metric_coverage_df)

    print("\nLATEST QUARTERLY FINANCIAL DATA")

    display(
        analysis_df.groupby("Ticker").tail(1)[[
            "Ticker",
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Quarter_End",
            "Revenue",
            "Gross_Profit",
            "Operating_Income",
            "Net_Income",
            "R_and_D"
        ]]
    )

    assert len(quarterly_wide_df) == len(fiscal_calendar_df)

    print("\nDATASET STRUCTURE VALIDATION: PASS")


    # Original notebook cell 21
    # PHASE 6D.1: ADDITIONAL FINANCIAL TAG INVESTIGATION

    search_rules = {
        "AMAT": [
            "Selling",
            "GeneralAndAdministrative",
            "Marketing"
        ],
        "KLAC": [
            "OperatingIncome",
            "OperatingProfit",
            "OperatingExpenses",
            "GrossProfit",
            "NetIncome",
            "ProfitLoss"
        ]
    }

    additional_candidates = []

    for ticker, keywords in search_rules.items():

        facts = company_data[ticker]["facts"]["us-gaap"]

        for tag, fact in facts.items():

            if any(
                keyword.lower() in tag.lower()
                for keyword in keywords
            ):

                records = fact.get("units", {}).get("USD", [])

                recent_records = [
                    record for record in records
                    if "2018-01-01" <= record.get("end", "")
                    <= "2026-12-03"
                    and record.get("filed", "9999-12-31")
                    <= "2026-12-03"
                ]

                dates = [
                    record["end"]
                    for record in recent_records
                ]

                if recent_records:

                    additional_candidates.append({
                        "Ticker": ticker,
                        "XBRL_Tag": tag,
                        "Label": fact.get("label"),
                        "Observations": len(recent_records),
                        "Earliest_Date": min(dates),
                        "Latest_Date": max(dates)
                    })

    additional_candidates_df = pd.DataFrame(
        additional_candidates
    )

    print("ADDITIONAL FINANCIAL TAG INVESTIGATION")

    display(additional_candidates_df)

    print("Candidate tags identified:",
          len(additional_candidates_df))

    # Original notebook cell 22
    # PHASE 6D: FINANCIAL DATA GAP INVESTIGATION

    # Investigate KLA's existing operating income observations

    kla_operating_df = financial_df[
        financial_df["Ticker"].eq("KLAC")
        & financial_df["Financial_Metric"].eq("Operating_Income")
    ].copy()

    print("KLA OPERATING INCOME - HISTORICAL COVERAGE")

    display(
        kla_operating_df.groupby("XBRL_Tag").agg(
            Observations=("Value", "size"),
            Earliest_Date=("End_Date", "min"),
            Latest_Date=("End_Date", "max")
        )
    )

    # Investigate alternative operating income tags

    kla_facts = company_data["KLAC"]["facts"]["us-gaap"]

    operating_candidates = []

    for tag, fact in kla_facts.items():

        if "Operating" in tag:

            records = fact.get("units", {}).get("USD", [])

            dates = [
                r["end"] for r in records
                if r.get("end")
            ]

            if dates:

                operating_candidates.append({
                    "XBRL_Tag": tag,
                    "Label": fact.get("label"),
                    "Observations": len(records),
                    "Earliest_Date": min(dates),
                    "Latest_Date": max(dates)
                })

    print("\nALTERNATIVE OPERATING METRIC TAGS")

    display(pd.DataFrame(operating_candidates))

    # Identify missing Applied Materials revenue quarters

    print("\nAMAT MISSING REVENUE QUARTERS")

    display(
        quarterly_long_df[
            quarterly_long_df["Ticker"].eq("AMAT")
            & quarterly_long_df["Financial_Metric"].eq("Revenue")
            & quarterly_long_df["Quarter_End"].ge("2018-01-01")
            & quarterly_long_df["Value"].isna()
        ][[
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Quarter_End",
            "Selection_Method"
        ]]
    )


    # Original notebook cell 23
    # PHASE 6E: ACCOUNTING IDENTITY RECOVERY AUDIT

    # Preserve the original normalized dataset
    recovery_candidates = []
    identity_checks = []

    required_metrics = [
        "Revenue",
        "Cost_of_Revenue",
        "Gross_Profit"
    ]

    for keys, group in quarterly_long_df.groupby(
        ["Ticker", "Fiscal_Year", "Fiscal_Quarter"]
    ):

        ticker, fiscal_year, fiscal_quarter = keys

        records = group.set_index("Financial_Metric")

        values = records["Value"].to_dict()

        revenue = values.get("Revenue", np.nan)
        cost = values.get("Cost_of_Revenue", np.nan)
        gross_profit = values.get("Gross_Profit", np.nan)

        # STEP 1: Test existing accounting identities

        if all(pd.notna(values.get(m))
               for m in required_metrics):

            difference = revenue - cost - gross_profit

            identity_checks.append({
                "Ticker": ticker,
                "Fiscal_Year": fiscal_year,
                "Fiscal_Quarter": fiscal_quarter,
                "Difference_USD": difference,
                "Status": (
                    "PASS" if difference == 0
                    else "REVIEW"
                )
            })

        # STEP 2: Identify missing financial variables

        missing = [
            m for m in required_metrics
            if pd.isna(values.get(m))
        ]

        # Recover only when exactly one variable is missing

        if len(missing) != 1:
            continue

        target = missing[0]

        # Do not overwrite quarantined conflicts

        if records.loc[target, "Selection_Method"] != "MISSING":
            continue

        # Require directly reported input variables

        inputs = [
            m for m in required_metrics
            if m != target
        ]

        if not records.loc[
            inputs, "Selection_Method"
        ].eq("DIRECT_REPORTED").all():

            continue

        # STEP 3: Derive candidate financial value

        if target == "Cost_of_Revenue":

            recovered_value = revenue - gross_profit
            formula = "Revenue - Gross Profit"

        elif target == "Gross_Profit":

            recovered_value = revenue - cost
            formula = "Revenue - Cost of Revenue"

        else:

            recovered_value = gross_profit + cost
            formula = "Gross Profit + Cost of Revenue"

        # STEP 4: Preserve source lineage

        source_filings = records.loc[
            inputs, "Source_Filings"
        ]

        same_filing = (
            source_filings.nunique() == 1
            and source_filings.ne("").all()
        )

        recovery_candidates.append({
            "Ticker": ticker,
            "Fiscal_Year": fiscal_year,
            "Fiscal_Quarter": fiscal_quarter,
            "Quarter_End": group["Quarter_End"].iloc[0],
            "Recovered_Metric": target,
            "Candidate_Value": recovered_value,
            "Formula": formula,
            "Source_Metrics": " | ".join(inputs),
            "Source_Filings": " | ".join(source_filings),
            "Source_Observation_IDs": " | ".join(
                records.loc[inputs, "Source_Observation_IDs"]
            ),
            "Same_Source_Filing": same_filing,
            "Status": "PENDING_VALIDATION"
        })

    identity_checks_df = pd.DataFrame(identity_checks)

    recovery_candidates_df = pd.DataFrame(
        recovery_candidates
    )

    print("ACCOUNTING IDENTITY VALIDATION")
    print("=" * 60)

    print("Existing identities tested:",
          len(identity_checks_df))

    if not identity_checks_df.empty:

        display(pd.crosstab(
            identity_checks_df["Ticker"],
            identity_checks_df["Status"]
        ))

        print("\nACCOUNTING IDENTITY EXCEPTIONS")

        display(
            identity_checks_df[
                identity_checks_df["Status"].eq("REVIEW")
            ].head(10)
        )

    print("\nPOTENTIALLY RECOVERABLE FINANCIAL RECORDS")

    print("Recovery candidates:",
          len(recovery_candidates_df))

    if not recovery_candidates_df.empty:

        display(pd.crosstab(
            recovery_candidates_df["Recovered_Metric"],
            recovery_candidates_df["Ticker"]
        ))

        display(recovery_candidates_df[[
            "Ticker",
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Recovered_Metric",
            "Candidate_Value",
            "Same_Source_Filing"
        ]].head(20))

    print("\nOriginal dataset remains unchanged.")


    # Original notebook cell 24
    # PHASE 6F: CONTROLLED FINANCIAL DATA RECOVERY

    quarterly_enriched_df = quarterly_long_df.copy()

    quarterly_enriched_df["Recovery_Notes"] = ""
    quarterly_enriched_df["Source_URL"] = ""

    recovery_log = []

    # STEP 1: Accounting identity recovery

    # Individually checked source benchmarks
    verified_benchmarks = {
        ("LRCX", 2027, 1, "Cost_of_Revenue"): 3920565000,
        ("LRCX", 2026, 1, "Cost_of_Revenue"): 2639294000,
        ("KLAC", 2027, 1, "Gross_Profit"): 2558224000
    }

    source_urls = {
        "LRCX": (
            "https://www.sec.gov/Archives/edgar/data/"
            "707549/000070754926000054/lrcx-20260927.htm"
        ),
        "KLAC": (
            "https://www.sec.gov/Archives/edgar/data/"
            "319201/000031920126000034/klac-20260930.htm"
        )
    }

    for _, row in recovery_candidates_df.iterrows():

        if not row["Same_Source_Filing"]:
            continue

        ticker = row["Ticker"]
        fy = int(row["Fiscal_Year"])
        fq = int(row["Fiscal_Quarter"])
        metric = row["Recovered_Metric"]

        value = row["Candidate_Value"]

        if not np.isfinite(value) or value < 0:
            continue

        mask = (
            quarterly_enriched_df["Ticker"].eq(ticker)
            & quarterly_enriched_df["Fiscal_Year"].eq(fy)
            & quarterly_enriched_df["Fiscal_Quarter"].eq(fq)
            & quarterly_enriched_df["Financial_Metric"].eq(metric)
        )

        assert mask.sum() == 1

        target = quarterly_enriched_df.loc[mask].iloc[0]

        # Never overwrite existing values
        # or unresolved conflicts

        if pd.notna(target["Value"]):
            continue

        if target["Selection_Method"] != "MISSING":
            continue

        key = (ticker, fy, fq, metric)

        benchmark = verified_benchmarks.get(key)

        if benchmark is not None:

            assert value == benchmark

            status = "IDENTITY_SOURCE_RECONCILED"

        else:

            status = "IDENTITY_DERIVED_PROVISIONAL"

        # Recover source observation records

        source_ids = [
            int(x.strip())
            for x in row["Source_Observation_IDs"].split("|")
            if x.strip()
        ]

        inputs = canonical_financial_df[
            canonical_financial_df["Observation_ID"]
            .isin(source_ids)
        ]

        assert set(inputs["Observation_ID"]) == set(source_ids)

        quarterly_enriched_df.loc[mask, "Value"] = value

        quarterly_enriched_df.loc[
            mask, "Selection_Method"
        ] = status

        quarterly_enriched_df.loc[
            mask, "Source_Observation_IDs"
        ] = row["Source_Observation_IDs"]

        quarterly_enriched_df.loc[
            mask, "Source_Filings"
        ] = row["Source_Filings"]

        quarterly_enriched_df.loc[
            mask, "Source_Tags"
        ] = " | ".join(inputs["XBRL_Tag"].unique())

        quarterly_enriched_df.loc[
            mask, "Source_Availability_Date"
        ] = inputs["Filing_Date"].max()

        quarterly_enriched_df.loc[
            mask, "Recovery_Notes"
        ] = row["Formula"]

        if benchmark is not None:

            quarterly_enriched_df.loc[
                mask, "Source_URL"
            ] = source_urls[ticker]

        recovery_log.append({
            "Ticker": ticker,
            "Fiscal_Year": fy,
            "Fiscal_Quarter": fq,
            "Metric": metric,
            "Recovered_Value": value,
            "Method": status
        })


    # STEP 2: Recover AMAT FY2018 adjusted quarterly figures

    # Source: FY2019 Form 10-K, Note 17, page 105
    # Figures below are reported in millions of USD.

    amat_adjusted = {
        "Revenue": [4205, 4579, 4162, 3759],
        "Gross_Profit": [1940, 2056, 1864, 1657],
        "Net_Income": [165, 1100, 1016, 757]
    }

    # Reconcile quarterly figures to annual totals

    assert sum(amat_adjusted["Revenue"]) == 16705
    assert sum(amat_adjusted["Gross_Profit"]) == 7517
    assert sum(amat_adjusted["Net_Income"]) == 3038

    amat_source_url = (
        "https://www.sec.gov/Archives/edgar/data/"
        "6951/000000695119000046/amat-20191027.htm"
    )

    for metric, values in amat_adjusted.items():

        for quarter, amount in enumerate(values, start=1):

            value = amount * 1000000

            mask = (
                quarterly_enriched_df["Ticker"].eq("AMAT")
                & quarterly_enriched_df["Fiscal_Year"].eq(2018)
                & quarterly_enriched_df["Fiscal_Quarter"].eq(quarter)
                & quarterly_enriched_df["Financial_Metric"].eq(metric)
            )

            assert mask.sum() == 1

            existing = quarterly_enriched_df.loc[
                mask, "Value"
            ].iloc[0]

            if pd.notna(existing):

                if existing != value:

                    print(
                        f"REVIEW: AMAT FY2018 Q{quarter} "
                        f"{metric}: existing value differs."
                    )

                continue

            quarterly_enriched_df.loc[
                mask, "Value"
            ] = value

            quarterly_enriched_df.loc[
                mask, "Selection_Method"
            ] = "SOURCE_RECONCILED_ADJUSTMENT"

            quarterly_enriched_df.loc[
                mask, "Source_Filings"
            ] = "0000006951-19-000046"

            quarterly_enriched_df.loc[
                mask, "Source_Availability_Date"
            ] = pd.Timestamp("2019-12-13")

            quarterly_enriched_df.loc[
                mask, "Recovery_Notes"
            ] = "FY2019 10-K, Note 17, page 105"

            quarterly_enriched_df.loc[
                mask, "Source_URL"
            ] = amat_source_url

            recovery_log.append({
                "Ticker": "AMAT",
                "Fiscal_Year": 2018,
                "Fiscal_Quarter": quarter,
                "Metric": metric,
                "Recovered_Value": value,
                "Method": "SOURCE_RECONCILED_ADJUSTMENT"
            })


    # STEP 3: Generate recovery audit report

    recovery_log_df = pd.DataFrame(recovery_log)

    before = quarterly_long_df["Value"].notna().sum()

    after = quarterly_enriched_df["Value"].notna().sum()

    total = len(quarterly_enriched_df)

    assert len(quarterly_enriched_df) == len(quarterly_long_df)

    assert after - before == len(recovery_log_df)

    original_mask = quarterly_long_df["Value"].notna()

    assert quarterly_enriched_df.loc[
        original_mask, "Value"
    ].equals(
        quarterly_long_df.loc[original_mask, "Value"]
    )

    print("FINANCIAL DATA RECOVERY SUMMARY")
    print("=" * 60)

    print("Original populated records:", before)
    print("Newly recovered records:", after - before)
    print("Updated populated records:", after)
    print("Remaining missing records:", total - after)

    print(f"Original coverage: {before/total:.2%}")
    print(f"Updated coverage: {after/total:.2%}")

    print("\nRECOVERY BY COMPANY AND METHOD")

    display(pd.crosstab(
        recovery_log_df["Ticker"],
        recovery_log_df["Method"]
    ))

    print("\nRECOVERY AUDIT LOG")

    display(recovery_log_df)

    print("\nRECORD PRESERVATION TESTS: PASS")


    # Original notebook cell 25
    # PHASE 6G: ENRICHED ANALYTICAL DATASET

    quarterly_enriched_wide_df = (
        quarterly_enriched_df
        .pivot(
            index=quarter_keys,
            columns="Financial_Metric",
            values="Value"
        )
        .reset_index()
    )

    quarterly_enriched_wide_df.columns.name = None

    quarterly_enriched_wide_df = (
        quarterly_enriched_wide_df
        .sort_values(["Ticker", "Quarter_End"])
        .reset_index(drop=True)
    )

    analysis_enriched_df = quarterly_enriched_wide_df[
        quarterly_enriched_wide_df["Quarter_End"]
        .ge("2018-01-01")
    ].copy()

    metrics = list(metric_mapping)

    updated_coverage_df = (
        analysis_enriched_df
        .groupby("Ticker")[metrics]
        .agg(lambda x: x.notna().mean() * 100)
        .round(2)
        .T
    )

    coverage_improvement_df = (
        updated_coverage_df - metric_coverage_df
    ).round(2)

    print("UPDATED FINANCIAL METRIC COVERAGE")

    display(updated_coverage_df)

    print("\nCOVERAGE IMPROVEMENT (PERCENTAGE POINTS)")

    display(coverage_improvement_df)

    print("\nAMAT FY2018 RECOVERED QUARTERLY RESULTS")

    display(
        analysis_enriched_df[
            analysis_enriched_df["Ticker"].eq("AMAT")
            & analysis_enriched_df["Fiscal_Year"].eq(2018)
        ][[
            "Fiscal_Quarter",
            "Quarter_End",
            "Revenue",
            "Gross_Profit",
            "Net_Income"
        ]]
    )

    populated = analysis_enriched_df[metrics].notna().sum().sum()

    total = analysis_enriched_df[metrics].size

    print("\n2018-2026 ANALYTICAL COVERAGE")

    print("Populated values:", populated)
    print("Potential values:", total)
    print(f"Overall coverage: {populated/total:.2%}")


    # Original notebook cell 26
    # PHASE 6H: ADVANCED FINANCIAL METRIC RECONSTRUCTION

    from itertools import product

    # Define financial reconstruction rules

    reconstruction_rules = {
        ("AMAT", "SG_and_A"): [
            (["SellingAndMarketingExpense"], 1),
            (["GeneralAndAdministrativeExpense"], 1)
        ],

        ("KLAC", "Operating_Income"): [
            ([
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
            ], 1),

            ([
                "InterestExpense",
                "InterestAndDebtExpense"
            ], 1),

            (["OtherNonoperatingIncomeExpense"], -1)
        ],

        ("KLAC", "Net_Income"): [
            (["NetIncomeLoss"], 1)
        ]
    }


    # Retrieve observations for an exact reporting period

    def get_component_records(ticker, tags, start, end):

        facts = company_data[ticker]["facts"]["us-gaap"]

        results = []

        for tag in tags:

            records = (
                facts.get(tag, {})
                .get("units", {})
                .get("USD", [])
            )

            for record in records:

                if (
                    record.get("start") == start
                    and record.get("end") == end
                    and record.get("form") in [
                        "10-K", "10-Q", "10-K/A", "10-Q/A"
                    ]
                    and record.get("filed", "9999-12-31")
                        <= "2026-12-03"
                    and record.get("accn")
                    and record.get("val") is not None
                ):

                    results.append({
                        "Tag": tag,
                        "Value": record["val"],
                        "Filing": record["accn"],
                        "Filed": record["filed"]
                    })

        return results


    # Generate reconstruction candidates

    advanced_candidates = []

    for _, quarter in fiscal_calendar_df.iterrows():

        ticker = quarter["Ticker"]

        start = quarter["Quarter_Start"].strftime("%Y-%m-%d")
        end = quarter["Quarter_End"].strftime("%Y-%m-%d")

        for (company, metric), rules in reconstruction_rules.items():

            if company != ticker:
                continue

            components = [
                get_component_records(
                    ticker, tags, start, end
                )
                for tags, weight in rules
            ]

            # Every component must exist
            if not all(components):
                continue

            # Identify filings containing all components
            common_filings = set.intersection(*[
                set(r["Filing"] for r in component)
                for component in components
            ])

            possible_values = []

            for filing in common_filings:

                matched = [
                    [
                        r for r in component
                        if r["Filing"] == filing
                    ]
                    for component in components
                ]

                # Test all available component combinations

                for combination in product(*matched):

                    value = sum(
                        record["Value"] * rule[1]
                        for record, rule in zip(
                            combination, rules
                        )
                    )

                    possible_values.append({
                        "Value": value,
                        "Filing": filing,
                        "Filed": max(
                            r["Filed"] for r in combination
                        ),
                        "Tags": " | ".join(
                            r["Tag"] for r in combination
                        ),
                        "Component_Values": " | ".join(
                            str(r["Value"])
                            for r in combination
                        )
                    })

            if not possible_values:
                continue

            # Check whether alternative disclosures agree

            distinct_values = {
                r["Value"] for r in possible_values
            }

            selected = sorted(
                possible_values,
                key=lambda r: (
                    r["Filed"], r["Filing"], r["Tags"]
                ),
                reverse=True
            )[0]

            status = (
                "CONSISTENT_CANDIDATE"
                if len(distinct_values) == 1
                else "CONFLICT_REVIEW"
            )

            advanced_candidates.append({
                "Ticker": ticker,
                "Fiscal_Year": quarter["Fiscal_Year"],
                "Fiscal_Quarter": quarter["Fiscal_Quarter"],
                "Quarter_End": quarter["Quarter_End"],
                "Financial_Metric": metric,
                "Candidate_Value": (
                    selected["Value"]
                    if status == "CONSISTENT_CANDIDATE"
                    else np.nan
                ),
                "Source_Filing": selected["Filing"],
                "Source_Date": selected["Filed"],
                "Source_Tags": selected["Tags"],
                "Component_Values": selected["Component_Values"],
                "Distinct_Values": len(distinct_values),
                "Status": status
            })


    advanced_candidates_df = pd.DataFrame(advanced_candidates)

    print("ADVANCED RECONSTRUCTION SUMMARY")
    print("=" * 60)

    if not advanced_candidates_df.empty:

        display(pd.crosstab(
            [
                advanced_candidates_df["Ticker"],
                advanced_candidates_df["Financial_Metric"]
            ],
            advanced_candidates_df["Status"]
        ))

        print("\nLATEST RECONSTRUCTION CANDIDATES")

        display(
            advanced_candidates_df.sort_values("Quarter_End")
            .groupby(["Ticker", "Financial_Metric"])
            .tail(2)
        )

    else:
        print("No matching component combinations found.")

    print("\nOriginal financial dataset remains unchanged.")

    # Original notebook cell 27
    # PHASE 6I: RECONSTRUCTION VALIDATION

    benchmarks = {
        ("KLAC", 2027, 1, "Operating_Income"): 1861670000,
        ("AMAT", 2026, 3, "SG_and_A"): 411000000
    }

    benchmark_results = []

    for (ticker, fy, fq, metric), expected in benchmarks.items():

        matching = advanced_candidates_df[
            advanced_candidates_df["Ticker"].eq(ticker)
            & advanced_candidates_df["Fiscal_Year"].eq(fy)
            & advanced_candidates_df["Fiscal_Quarter"].eq(fq)
            & advanced_candidates_df["Financial_Metric"].eq(metric)
        ]

        actual = (
            matching["Candidate_Value"].iloc[0]
            if not matching.empty
            else np.nan
        )

        benchmark_results.append({
            "Ticker": ticker,
            "Metric": metric,
            "Expected_Value": expected,
            "Calculated_Value": actual,
            "Difference": actual - expected,
            "Status": (
                "PASS"
                if pd.notna(actual) and actual == expected
                else "REVIEW"
            )
        })

    benchmark_results_df = pd.DataFrame(benchmark_results)

    print("SOURCE BENCHMARK VALIDATION")

    display(benchmark_results_df)


    # Compare candidates with the current dataset

    candidate_comparison_df = advanced_candidates_df.merge(
        quarterly_enriched_df[[
            "Ticker",
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Financial_Metric",
            "Value",
            "Selection_Method"
        ]],
        on=[
            "Ticker",
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Financial_Metric"
        ],
        how="left",
        validate="one_to_one"
    )

    candidate_comparison_df["Difference"] = (
        candidate_comparison_df["Candidate_Value"]
        - candidate_comparison_df["Value"]
    )

    potential_recoveries_df = candidate_comparison_df[
        candidate_comparison_df["Value"].isna()
        & candidate_comparison_df["Status"].eq(
            "CONSISTENT_CANDIDATE"
        )
    ].copy()

    print("\nPOTENTIAL ADDITIONAL RECOVERIES")

    print("Candidate records:", len(potential_recoveries_df))

    display(pd.crosstab(
        potential_recoveries_df["Financial_Metric"],
        potential_recoveries_df["Ticker"]
    ))

    print("\nEXISTING VALUES REQUIRING REVIEW")

    existing_disagreements_df = candidate_comparison_df[
        candidate_comparison_df["Value"].notna()
        & candidate_comparison_df["Candidate_Value"].notna()
        & candidate_comparison_df["Difference"].ne(0)
    ]

    display(existing_disagreements_df)

    print("\nNo existing financial values overwritten.")

    # Original notebook cell 28
    # PHASE 6J: CONTROLLED ADVANCED RECOVERY

    quarterly_review_df = quarterly_enriched_df.copy()

    quarterly_review_df["Source_Component_Values"] = ""

    eligible_metrics = {
        ("AMAT", "SG_and_A"),
        ("KLAC", "Net_Income")
    }

    advanced_recovery_log = []

    for _, row in potential_recoveries_df.iterrows():

        ticker = row["Ticker"]
        metric = row["Financial_Metric"]
        fy = int(row["Fiscal_Year"])
        fq = int(row["Fiscal_Quarter"])
        value = row["Candidate_Value"]

        # Hold KLA operating income pending validation
        if (ticker, metric) not in eligible_metrics:
            continue

        if not np.isfinite(value):
            continue

        # Enforce parent-attributable net income definition
        if ticker == "KLAC" and metric == "Net_Income":

            if row["Source_Tags"] != "NetIncomeLoss":
                continue

        mask = (
            quarterly_review_df["Ticker"].eq(ticker)
            & quarterly_review_df["Fiscal_Year"].eq(fy)
            & quarterly_review_df["Fiscal_Quarter"].eq(fq)
            & quarterly_review_df["Financial_Metric"].eq(metric)
        )

        assert mask.sum() == 1

        target = quarterly_review_df.loc[mask].iloc[0]

        # Never overwrite existing financial values
        if pd.notna(target["Value"]):
            continue

        previous_method = target["Selection_Method"]

        allowed_methods = (
            ["MISSING"]
            if ticker == "AMAT"
            else ["MISSING", "UNRESOLVED_CONFLICT"]
        )

        if previous_method not in allowed_methods:
            continue

        method = (
            "COMPONENT_AGGREGATION_PROVISIONAL"
            if metric == "SG_and_A"
            else "PARENT_NET_INCOME_SELECTED"
        )

        quarterly_review_df.loc[mask, "Value"] = value

        quarterly_review_df.loc[
            mask, "Selection_Method"
        ] = method

        quarterly_review_df.loc[
            mask, "Source_Filings"
        ] = row["Source_Filing"]

        quarterly_review_df.loc[
            mask, "Source_Tags"
        ] = row["Source_Tags"]

        quarterly_review_df.loc[
            mask, "Source_Component_Values"
        ] = row["Component_Values"]

        quarterly_review_df.loc[
            mask, "Source_Availability_Date"
        ] = pd.Timestamp(row["Source_Date"])

        quarterly_review_df.loc[
            mask, "Recovery_Notes"
        ] = (
            "Selling and marketing plus G&A; same filing"
            if metric == "SG_and_A"
            else "Parent-attributable net income preferred"
        )

        advanced_recovery_log.append({
            "Ticker": ticker,
            "Fiscal_Year": fy,
            "Fiscal_Quarter": fq,
            "Metric": metric,
            "Recovered_Value": value,
            "Previous_Method": previous_method,
            "New_Method": method,
            "Source_Filing": row["Source_Filing"]
        })


    advanced_recovery_log_df = pd.DataFrame(
        advanced_recovery_log
    )

    # Quality assurance controls

    before = quarterly_enriched_df["Value"].notna().sum()
    after = quarterly_review_df["Value"].notna().sum()
    total = len(quarterly_review_df)

    original_mask = quarterly_enriched_df["Value"].notna()

    assert quarterly_review_df.loc[
        original_mask, "Value"
    ].equals(
        quarterly_enriched_df.loc[original_mask, "Value"]
    )

    assert after - before == len(advanced_recovery_log_df)

    assert len(quarterly_review_df) == total

    print("ADVANCED FINANCIAL RECOVERY SUMMARY")
    print("=" * 60)

    print("Original populated records:", before)
    print("Additional recoveries:", after - before)
    print("Updated populated records:", after)
    print("Remaining missing records:", total - after)
    print(f"Updated coverage: {after/total:.2%}")

    if not advanced_recovery_log_df.empty:

        display(pd.crosstab(
            advanced_recovery_log_df["Metric"],
            advanced_recovery_log_df["Ticker"]
        ))

    print("\nUPDATED FINANCIAL COVERAGE")

    primary_window = quarterly_review_df[
        quarterly_review_df["Quarter_End"].ge("2018-01-01")
    ]

    display(
        primary_window.pivot_table(
            index="Financial_Metric",
            columns="Ticker",
            values="Value",
            aggfunc=lambda x: x.notna().mean() * 100
        ).round(2)
    )

    print("\nRECORD PRESERVATION TESTS: PASS")


    # Original notebook cell 29
    # PHASE 6K: TARGETED KLA BENCHMARK INVESTIGATION

    target_start = "2026-07-01"
    target_end = "2026-09-30"

    kla_facts = company_data["KLAC"]["facts"]["us-gaap"]

    keywords = [
        "BeforeIncomeTax",
        "BeforeTax",
        "InterestExpense",
        "InterestAndDebt",
        "Nonoperating",
        "OtherIncome",
        "OtherExpense"
    ]

    target_records = []

    for tag, fact in kla_facts.items():

        if not any(
            keyword.lower() in tag.lower()
            for keyword in keywords
        ):
            continue

        for record in fact.get("units", {}).get("USD", []):

            if (
                record.get("start") == target_start
                and record.get("end") == target_end
                and record.get("filed", "9999-12-31")
                    <= "2026-12-03"
            ):

                target_records.append({
                    "XBRL_Tag": tag,
                    "Label": fact.get("label"),
                    "Value_USD": record.get("val"),
                    "Filing": record.get("accn"),
                    "Filing_Date": record.get("filed"),
                    "Form": record.get("form")
                })

    target_records_df = pd.DataFrame(target_records)

    print("KLA FY2027 Q1 - COMPONENT INVESTIGATION")
    print("=" * 60)

    pd.set_option("display.max_colwidth", None)

    display(target_records_df)

    print("Matching component records:",
          len(target_records_df))


    # Original notebook cell 30
    # PHASE 7A: ANNUAL-TO-QUARTERLY RECONCILIATION

    flow_metrics = [
        metric for metric in metric_mapping
        if metric not in stock_metrics
    ]

    annual_sources = canonical_financial_df[
        canonical_financial_df["Period_Type"].eq("Annual")
    ].copy()

    annual_reconciliation = []

    for (ticker, fy), calendar in fiscal_calendar_df.groupby(
        ["Ticker", "Fiscal_Year"]
    ):

        calendar = calendar.sort_values("Fiscal_Quarter")

        # Test completed fiscal years only
        if set(calendar["Fiscal_Quarter"]) != {1, 2, 3, 4}:
            continue

        fy_start = calendar["Fiscal_Year_Start"].iloc[0]
        fy_end = calendar["Quarter_End"].iloc[-1]

        for metric in flow_metrics:

            quarters = quarterly_review_df[
                quarterly_review_df["Ticker"].eq(ticker)
                & quarterly_review_df["Fiscal_Year"].eq(fy)
                & quarterly_review_df["Financial_Metric"].eq(metric)
            ].sort_values("Fiscal_Quarter")

            annual = annual_sources[
                annual_sources["Ticker"].eq(ticker)
                & annual_sources["Financial_Metric"].eq(metric)
                & annual_sources["Start_Date"].eq(fy_start)
                & annual_sources["End_Date"].eq(fy_end)
            ]

            quarter_count = quarters["Value"].notna().sum()

            annual_value = np.nan
            quarterly_total = np.nan
            difference = np.nan
            annual_source_reused = False
            annual_tag = ""

            if len(annual) == 1:

                annual_row = annual.iloc[0]

                annual_value = annual_row["Value"]
                annual_tag = annual_row["XBRL_Tag"]

                annual_id = str(
                    annual_row["Observation_ID"]
                )

                source_ids = " | ".join(
                    quarters["Source_Observation_IDs"]
                    .fillna("").astype(str)
                )

                annual_source_reused = annual_id in {
                    x.strip()
                    for x in source_ids.split("|")
                }

            if quarter_count == 4:

                quarterly_total = quarters["Value"].sum()

            if quarter_count != 4:

                status = "INCOMPLETE_QUARTERS"

            elif len(annual) != 1:

                status = "ANNUAL_SOURCE_UNAVAILABLE"

            else:

                difference = quarterly_total - annual_value

                if difference == 0:

                    status = (
                        "MATCH_ANNUAL_SOURCE_REUSED"
                        if annual_source_reused
                        else "MATCH_NO_DIRECT_ANNUAL_REUSE"
                    )

                else:

                    status = "DIFFERENCE_REVIEW"

            annual_reconciliation.append({
                "Ticker": ticker,
                "Fiscal_Year": fy,
                "Financial_Metric": metric,
                "Available_Quarters": quarter_count,
                "Quarterly_Total": quarterly_total,
                "Annual_Reported": annual_value,
                "Difference_USD": difference,
                "Annual_XBRL_Tag": annual_tag,
                "Annual_Source_Reused": annual_source_reused,
                "Status": status
            })


    annual_reconciliation_df = pd.DataFrame(
        annual_reconciliation
    )

    print("ANNUAL FINANCIAL RECONCILIATION")
    print("=" * 60)

    display(pd.crosstab(
        annual_reconciliation_df["Ticker"],
        annual_reconciliation_df["Status"]
    ))

    print("\nRECONCILIATION DIFFERENCES")

    reconciliation_exceptions_df = (
        annual_reconciliation_df[
            annual_reconciliation_df["Status"]
            .eq("DIFFERENCE_REVIEW")
        ].copy()
    )

    display(reconciliation_exceptions_df)

    print("\nTOTAL ANNUAL CHECKS:",
          len(annual_reconciliation_df))

    print("DIFFERENCES REQUIRING REVIEW:",
          len(reconciliation_exceptions_df))


    # Original notebook cell 31
    # PHASE 6H-R: CORRECTED FINANCIAL RECONSTRUCTION

    from itertools import product

    # Protect our existing financial dataset

    quarterly_backup_6hr_df = quarterly_review_df.copy(deep=True)

    print("Original records:",
          len(quarterly_backup_6hr_df))

    print("Original populated values:",
          quarterly_backup_6hr_df["Value"].notna().sum())


    # STEP 1: Corrected financial reconstruction rules

    reconstruction_rules_v2 = {

        ("AMAT", "SG_and_A"): [
            (["SellingAndMarketingExpense"], 1),
            (["GeneralAndAdministrativeExpense"], 1)
        ],

        ("KLAC", "Operating_Income"): [
            ([
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                "IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
            ], 1),

            ([
                "InterestExpense",
                "InterestAndDebtExpense",
                "InterestExpenseNonoperating"
            ], 1),

            (["OtherNonoperatingIncomeExpense"], -1)
        ],

        ("KLAC", "Net_Income"): [
            (["NetIncomeLoss"], 1)
        ]
    }


    # STEP 2: Retrieve exact financial reporting periods

    def get_component_records_v2(ticker, tags, start, end):

        facts = company_data[ticker]["facts"]["us-gaap"]

        results = []

        for tag in tags:

            records = (
                facts.get(tag, {})
                .get("units", {})
                .get("USD", [])
            )

            for record in records:

                if (
                    record.get("start") == start
                    and record.get("end") == end
                    and record.get("form") in [
                        "10-K", "10-Q", "10-K/A", "10-Q/A"
                    ]
                    and record.get("filed", "9999-12-31")
                        <= "2026-12-03"
                    and record.get("accn")
                    and record.get("val") is not None
                ):

                    results.append({
                        "Tag": tag,
                        "Value": record["val"],
                        "Filing": record["accn"],
                        "Filed": record["filed"]
                    })

        return results


    # STEP 3: Generate corrected reconstruction candidates

    advanced_candidates_v2 = []

    for _, quarter in fiscal_calendar_df.iterrows():

        ticker = quarter["Ticker"]

        start = quarter["Quarter_Start"].strftime("%Y-%m-%d")
        end = quarter["Quarter_End"].strftime("%Y-%m-%d")

        for (company, metric), rules in reconstruction_rules_v2.items():

            if company != ticker:
                continue

            components = [
                get_component_records_v2(
                    ticker, tags, start, end
                )
                for tags, weight in rules
            ]

            # Require every financial component

            if not all(components):
                continue

            # Require components from the same SEC filing

            common_filings = set.intersection(*[
                set(r["Filing"] for r in component)
                for component in components
            ])

            possible_values = []

            for filing in common_filings:

                matched = [
                    [
                        r for r in component
                        if r["Filing"] == filing
                    ]
                    for component in components
                ]

                for combination in product(*matched):

                    value = sum(
                        record["Value"] * rule[1]
                        for record, rule in zip(
                            combination, rules
                        )
                    )

                    possible_values.append({
                        "Value": value,
                        "Filing": filing,
                        "Filed": max(
                            r["Filed"] for r in combination
                        ),
                        "Tags": " | ".join(
                            r["Tag"] for r in combination
                        ),
                        "Component_Values": " | ".join(
                            str(r["Value"])
                            for r in combination
                        )
                    })

            if not possible_values:
                continue

            # Identify conflicting reconstruction values

            distinct_values = {
                r["Value"] for r in possible_values
            }

            selected = sorted(
                possible_values,
                key=lambda r: (
                    r["Filed"],
                    r["Filing"],
                    r["Tags"]
                ),
                reverse=True
            )[0]

            status = (
                "CONSISTENT_CANDIDATE"
                if len(distinct_values) == 1
                else "CONFLICT_REVIEW"
            )

            advanced_candidates_v2.append({
                "Ticker": ticker,
                "Fiscal_Year": quarter["Fiscal_Year"],
                "Fiscal_Quarter": quarter["Fiscal_Quarter"],
                "Quarter_End": quarter["Quarter_End"],
                "Financial_Metric": metric,
                "Candidate_Value": (
                    selected["Value"]
                    if status == "CONSISTENT_CANDIDATE"
                    else np.nan
                ),
                "Source_Filing": selected["Filing"],
                "Source_Date": selected["Filed"],
                "Source_Tags": selected["Tags"],
                "Component_Values": selected["Component_Values"],
                "Distinct_Values": len(distinct_values),
                "Status": status
            })


    # STEP 4: Construct corrected candidate dataset

    advanced_candidates_v2_df = pd.DataFrame(
        advanced_candidates_v2
    )

    assert not advanced_candidates_v2_df.empty

    assert not advanced_candidates_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter",
        "Financial_Metric"
    ]).any()


    # STEP 5: Display reconstruction results

    print("\nCORRECTED RECONSTRUCTION SUMMARY")
    print("=" * 60)

    display(pd.crosstab(
        [
            advanced_candidates_v2_df["Ticker"],
            advanced_candidates_v2_df["Financial_Metric"]
        ],
        advanced_candidates_v2_df["Status"]
    ))

    print("\nLATEST RECONSTRUCTION CANDIDATES")

    display(
        advanced_candidates_v2_df
        .sort_values("Quarter_End")
        .groupby(["Ticker", "Financial_Metric"])
        .tail(2)
    )

    # Verify the original dataset remains unchanged

    assert quarterly_review_df.equals(
        quarterly_backup_6hr_df
    )

    print("\nOriginal dataset preservation: PASS")
    print("PHASE 6H-R: COMPLETE")


    # Original notebook cell 32
    # PHASE 6I-R: CORRECTED BENCHMARK VALIDATION

    benchmarks_v2 = {
        ("KLAC", 2027, 1, "Operating_Income"): 1861670000,
        ("AMAT", 2026, 3, "SG_and_A"): 411000000
    }

    benchmark_results_v2 = []

    for (ticker, fy, fq, metric), expected in benchmarks_v2.items():

        matching = advanced_candidates_v2_df[
            advanced_candidates_v2_df["Ticker"].eq(ticker)
            & advanced_candidates_v2_df["Fiscal_Year"].eq(fy)
            & advanced_candidates_v2_df["Fiscal_Quarter"].eq(fq)
            & advanced_candidates_v2_df["Financial_Metric"].eq(metric)
        ]

        actual = (
            matching["Candidate_Value"].iloc[0]
            if len(matching) == 1
            else np.nan
        )

        benchmark_results_v2.append({
            "Ticker": ticker,
            "Metric": metric,
            "Expected_Value": expected,
            "Calculated_Value": actual,
            "Difference": actual - expected,
            "Status": (
                "PASS"
                if pd.notna(actual) and actual == expected
                else "REVIEW"
            )
        })

    benchmark_results_v2_df = pd.DataFrame(
        benchmark_results_v2
    )

    print("CORRECTED SOURCE BENCHMARK VALIDATION")
    print("=" * 60)

    display(benchmark_results_v2_df)


    # Compare against our latest completed dataset

    candidate_comparison_v2_df = (
        advanced_candidates_v2_df.merge(
            quarterly_backup_6hr_df[[
                "Ticker",
                "Fiscal_Year",
                "Fiscal_Quarter",
                "Financial_Metric",
                "Value",
                "Selection_Method"
            ]],
            on=[
                "Ticker",
                "Fiscal_Year",
                "Fiscal_Quarter",
                "Financial_Metric"
            ],
            how="left",
            validate="one_to_one"
        )
    )

    candidate_comparison_v2_df["Difference"] = (
        candidate_comparison_v2_df["Candidate_Value"]
        - candidate_comparison_v2_df["Value"]
    )


    # Isolate additional KLA operating income recoveries

    kla_candidates_v2_df = candidate_comparison_v2_df[
        candidate_comparison_v2_df["Ticker"].eq("KLAC")
        & candidate_comparison_v2_df["Financial_Metric"]
          .eq("Operating_Income")
        & candidate_comparison_v2_df["Value"].isna()
        & candidate_comparison_v2_df["Selection_Method"]
          .eq("MISSING")
        & candidate_comparison_v2_df["Status"]
          .eq("CONSISTENT_CANDIDATE")
    ].copy()

    print("\nNEW KLA OPERATING INCOME CANDIDATES")

    print("Potential recoveries:",
          len(kla_candidates_v2_df))

    display(kla_candidates_v2_df[[
        "Fiscal_Year",
        "Fiscal_Quarter",
        "Quarter_End",
        "Candidate_Value",
        "Source_Filing",
        "Status"
    ]])


    # Verify no existing financial values disagree

    existing_disagreements_v2_df = (
        candidate_comparison_v2_df[
            candidate_comparison_v2_df["Value"].notna()
            & candidate_comparison_v2_df["Candidate_Value"].notna()
            & candidate_comparison_v2_df["Difference"].ne(0)
        ]
    )

    print("\nEXISTING VALUES REQUIRING REVIEW")

    display(existing_disagreements_v2_df)

    print("\nExisting disagreements:",
          len(existing_disagreements_v2_df))

    print("\nOriginal dataset remains unchanged.")
    print("PHASE 6I-R: COMPLETE")


    # Original notebook cell 33
    # PHASE 6L-R: PROTECTED KLA OPERATING INCOME RECOVERY

    # STEP 1: Benchmark quality controls

    assert len(benchmark_results_v2_df) == 2

    assert benchmark_results_v2_df["Status"].eq("PASS").all(), (
        "STOP: Benchmark validation failed."
    )

    assert existing_disagreements_v2_df.empty, (
        "STOP: Existing financial disagreements require review."
    )

    assert not kla_candidates_v2_df.empty, (
        "STOP: No eligible recovery candidates."
    )

    assert quarterly_review_df.equals(
        quarterly_backup_6hr_df
    ), "STOP: Original dataset changed."


    # STEP 2: Create a protected working copy

    quarterly_working_v2_df = (
        quarterly_backup_6hr_df.copy(deep=True)
    )

    kla_recovery_log_v2 = []

    modified_indices = []


    # STEP 3: Apply eligible KLA operating income recoveries

    for _, row in kla_candidates_v2_df.iterrows():

        mask = (
            quarterly_working_v2_df["Ticker"].eq("KLAC")
            & quarterly_working_v2_df["Fiscal_Year"]
              .eq(row["Fiscal_Year"])
            & quarterly_working_v2_df["Fiscal_Quarter"]
              .eq(row["Fiscal_Quarter"])
            & quarterly_working_v2_df["Financial_Metric"]
              .eq("Operating_Income")
        )

        assert mask.sum() == 1

        target = quarterly_working_v2_df.loc[mask].iloc[0]

        # Never overwrite existing financial data

        if pd.notna(target["Value"]):
            continue

        if target["Selection_Method"] != "MISSING":
            continue

        value = row["Candidate_Value"]

        if not np.isfinite(value):
            continue

        quarterly_working_v2_df.loc[
            mask, "Value"
        ] = value

        quarterly_working_v2_df.loc[
            mask, "Selection_Method"
        ] = "RECONSTRUCTED_OPERATING_INCOME"

        quarterly_working_v2_df.loc[
            mask, "Source_Filings"
        ] = row["Source_Filing"]

        quarterly_working_v2_df.loc[
            mask, "Source_Tags"
        ] = row["Source_Tags"]

        quarterly_working_v2_df.loc[
            mask, "Source_Component_Values"
        ] = row["Component_Values"]

        quarterly_working_v2_df.loc[
            mask, "Source_Availability_Date"
        ] = pd.Timestamp(row["Source_Date"])

        quarterly_working_v2_df.loc[
            mask, "Recovery_Notes"
        ] = (
            "Calculated subtotal: EBT + interest expense "
            "- other nonoperating income; provisional"
        )

        modified_indices.extend(
            quarterly_working_v2_df.index[mask].tolist()
        )

        kla_recovery_log_v2.append({
            "Ticker": "KLAC",
            "Fiscal_Year": row["Fiscal_Year"],
            "Fiscal_Quarter": row["Fiscal_Quarter"],
            "Quarter_End": row["Quarter_End"],
            "Operating_Income": value,
            "Source_Filing": row["Source_Filing"],
            "Source_Tags": row["Source_Tags"]
        })


    kla_recovery_log_v2_df = pd.DataFrame(
        kla_recovery_log_v2
    )


    # STEP 4: Verify all unchanged records

    unchanged_mask = (
        ~quarterly_backup_6hr_df.index.isin(
            modified_indices
        )
    )

    assert quarterly_working_v2_df.loc[
        unchanged_mask
    ].equals(
        quarterly_backup_6hr_df.loc[
            unchanged_mask
        ]
    ), "STOP: Unrelated records changed."


    # STEP 5: Verify original populated values

    original_mask = (
        quarterly_backup_6hr_df["Value"].notna()
    )

    assert quarterly_working_v2_df.loc[
        original_mask, "Value"
    ].equals(
        quarterly_backup_6hr_df.loc[
            original_mask, "Value"
        ]
    ), "STOP: Original financial values changed."


    # STEP 6: Verify record integrity

    assert quarterly_working_v2_df.shape == (
        quarterly_backup_6hr_df.shape
    )

    assert not quarterly_working_v2_df.duplicated([
        "Ticker",
        "Fiscal_Year",
        "Fiscal_Quarter",
        "Financial_Metric"
    ]).any()

    before = quarterly_backup_6hr_df[
        "Value"
    ].notna().sum()

    after = quarterly_working_v2_df[
        "Value"
    ].notna().sum()

    total = len(quarterly_working_v2_df)

    assert after - before == len(
        kla_recovery_log_v2_df
    )

    assert quarterly_review_df.equals(
        quarterly_backup_6hr_df
    )


    # STEP 7: Create new final analytical dataset

    quarterly_final_review_df = (
        quarterly_working_v2_df.copy(deep=True)
    )


    # STEP 8: Financial recovery summary

    print("FINAL KLA RECOVERY SUMMARY")
    print("=" * 60)

    print("Original populated records:", before)

    print("New operating income records:",
          after - before)

    print("Total populated records:", after)

    print("Remaining missing records:",
          total - after)

    print(f"Original coverage: {before/total:.2%}")

    print(f"Updated coverage: {after/total:.2%}")

    print("\nKLA OPERATING INCOME RECOVERY LOG")

    display(kla_recovery_log_v2_df)


    # STEP 9: Primary research coverage

    primary_window_v2_df = quarterly_final_review_df[
        quarterly_final_review_df["Quarter_End"]
        .ge("2018-01-01")
    ].copy()

    final_coverage_v2_df = (
        primary_window_v2_df
        .groupby(["Financial_Metric", "Ticker"])["Value"]
        .agg(lambda x: x.notna().mean() * 100)
        .unstack()
        .round(2)
    )

    print("\nFINAL FINANCIAL METRIC COVERAGE")

    display(final_coverage_v2_df)

    primary_populated = (
        primary_window_v2_df["Value"].notna().sum()
    )

    primary_total = len(primary_window_v2_df)

    print("\n2018-2026 PRIMARY RESEARCH COVERAGE")

    print("Populated values:", primary_populated)

    print("Potential values:", primary_total)

    print(
        f"Primary research coverage: "
        f"{primary_populated/primary_total:.2%}"
    )

    print("\nQUALITY ASSURANCE SUMMARY")
    print("=" * 60)

    print("Benchmark validation: PASS")
    print("Existing financial value preservation: PASS")
    print("Unrelated record preservation: PASS")
    print("Dataset dimensions: PASS")
    print("Record uniqueness: PASS")
    print("Recovery reconciliation: PASS")
    print("Original dataset protection: PASS")

    print("\nPHASE 6L-R: COMPLETE")


    # Original notebook cell 34
    # PHASE 7A-R: UPDATED ANNUAL FINANCIAL RECONCILIATION

    flow_metrics_v2 = [
        metric for metric in metric_mapping
        if metric not in stock_metrics
    ]

    annual_sources_v2_df = canonical_financial_df[
        canonical_financial_df["Period_Type"].eq("Annual")
    ].copy()

    annual_reconciliation_v2 = []

    for (ticker, fy), calendar in fiscal_calendar_df.groupby(
        ["Ticker", "Fiscal_Year"]
    ):

        calendar = calendar.sort_values(
            "Fiscal_Quarter"
        )

        # Only evaluate complete fiscal calendars

        if set(calendar["Fiscal_Quarter"]) != {1, 2, 3, 4}:
            continue

        fy_start = calendar["Fiscal_Year_Start"].iloc[0]

        fy_end = calendar["Quarter_End"].iloc[-1]

        for metric in flow_metrics_v2:

            quarters = quarterly_final_review_df[
                quarterly_final_review_df["Ticker"].eq(ticker)
                & quarterly_final_review_df["Fiscal_Year"].eq(fy)
                & quarterly_final_review_df["Financial_Metric"]
                  .eq(metric)
            ].sort_values("Fiscal_Quarter")

            annual = annual_sources_v2_df[
                annual_sources_v2_df["Ticker"].eq(ticker)
                & annual_sources_v2_df["Financial_Metric"].eq(metric)
                & annual_sources_v2_df["Start_Date"].eq(fy_start)
                & annual_sources_v2_df["End_Date"].eq(fy_end)
            ]

            quarter_count = quarters["Value"].notna().sum()

            annual_value = np.nan
            quarterly_total = np.nan
            difference = np.nan
            annual_source_reused = False
            annual_tag = ""

            if len(annual) == 1:

                annual_row = annual.iloc[0]

                annual_value = annual_row["Value"]

                annual_tag = annual_row["XBRL_Tag"]

                annual_id = str(
                    annual_row["Observation_ID"]
                )

                source_ids = " | ".join(
                    quarters["Source_Observation_IDs"]
                    .fillna("").astype(str)
                )

                annual_source_reused = annual_id in {
                    x.strip()
                    for x in source_ids.split("|")
                }

            if quarter_count == 4:

                quarterly_total = quarters["Value"].sum()

            if quarter_count != 4:

                status = "INCOMPLETE_QUARTERS"

            elif len(annual) != 1:

                status = "ANNUAL_SOURCE_UNAVAILABLE"

            else:

                difference = (
                    quarterly_total - annual_value
                )

                if difference == 0:

                    status = (
                        "MATCH_ANNUAL_SOURCE_REUSED"
                        if annual_source_reused
                        else "MATCH_NO_DIRECT_ANNUAL_REUSE"
                    )

                else:

                    status = "DIFFERENCE_REVIEW"

            annual_reconciliation_v2.append({
                "Ticker": ticker,
                "Fiscal_Year": fy,
                "Financial_Metric": metric,
                "Available_Quarters": quarter_count,
                "Quarterly_Total": quarterly_total,
                "Annual_Reported": annual_value,
                "Difference_USD": difference,
                "Annual_XBRL_Tag": annual_tag,
                "Annual_Source_Reused": annual_source_reused,
                "Status": status
            })


    annual_reconciliation_v2_df = pd.DataFrame(
        annual_reconciliation_v2
    )


    # Display reconciliation results

    print("UPDATED ANNUAL FINANCIAL RECONCILIATION")
    print("=" * 60)

    display(pd.crosstab(
        annual_reconciliation_v2_df["Ticker"],
        annual_reconciliation_v2_df["Status"]
    ))

    reconciliation_exceptions_v2_df = (
        annual_reconciliation_v2_df[
            annual_reconciliation_v2_df["Status"]
            .eq("DIFFERENCE_REVIEW")
        ].copy()
    )

    matched = (
        annual_reconciliation_v2_df["Status"]
        .isin([
            "MATCH_ANNUAL_SOURCE_REUSED",
            "MATCH_NO_DIRECT_ANNUAL_REUSE"
        ])
        .sum()
    )

    differences = len(
        reconciliation_exceptions_v2_df
    )

    testable = matched + differences

    print("\nTOTAL ANNUAL CHECKS:",
          len(annual_reconciliation_v2_df))

    print("Testable reconciliations:", testable)

    print("Successful reconciliations:", matched)

    print("Differences requiring review:", differences)

    if testable > 0:

        print(
            f"Reconciliation pass rate: "
            f"{matched/testable:.2%}"
        )

    print("\nRECONCILIATION EXCEPTIONS")

    display(reconciliation_exceptions_v2_df)

    print("\nPHASE 7A-R: COMPLETE")

    return {'annual_reconciliation_v2_df': annual_reconciliation_v2_df, 'canonical_audit_df': canonical_audit_df, 'canonical_financial_df': canonical_financial_df, 'financial_raw_df': financial_raw_df, 'fiscal_calendar_df': fiscal_calendar_df, 'harmonization_df': harmonization_df, 'np': np, 'pd': pd, 'plt': plt, 'quarter_keys': quarter_keys, 'quarterly_final_review_df': quarterly_final_review_df, 'validation_df': validation_df}
