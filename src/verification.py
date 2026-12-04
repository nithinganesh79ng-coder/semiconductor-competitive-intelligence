"""Reproducible snapshot stage, adapted from original notebook cells 60."""
from .common import display

import pandas as pd
import zipfile, hashlib, sqlite3, tempfile, csv, io
from pathlib import Path
from contextlib import closing

def verify_portfolio_snapshot(zip_path):

    zip_path = Path(zip_path)

    assert zip_path.exists(), "Portfolio ZIP not found."

    test_results = []


    # TEST 1: ZIP archive integrity

    with zipfile.ZipFile(zip_path, "r") as archive:

        assert archive.testzip() is None

        test_results.append({
            "Test": "ZIP archive integrity",
            "Status": "PASS"
        })


        # TEST 2: Locate the file integrity manifest

        manifest_candidates = [

            name for name in archive.namelist()

            if name.endswith(
                "/documentation/file_integrity_manifest.csv"
            )
        ]

        assert len(manifest_candidates) == 1

        manifest_path = manifest_candidates[0]

        prefix = manifest_path.rsplit(
            "documentation/", 1
        )[0]

        manifest = list(csv.DictReader(

            io.StringIO(

                archive.read(manifest_path)
                .decode("utf-8")
            )
        ))

        assert len(manifest) == 31

        assert len({
            row["File"] for row in manifest
        }) == len(manifest)


        # Verify every archived file against its hash

        for row in manifest:

            archived_file = prefix + row["File"]

            content = archive.read(archived_file)

            actual_hash = hashlib.sha256(
                content
            ).hexdigest()

            assert len(content) == int(row["Bytes"]), (
                f"File size mismatch: {row['File']}"
            )

            assert actual_hash == row["SHA256"], (
                f"SHA256 mismatch: {row['File']}"
            )

        expected_members = {

            prefix + row["File"]

            for row in manifest
        } | {manifest_path}

        actual_members = {

            member.filename

            for member in archive.infolist()

            if not member.is_dir()
        }

        assert actual_members == expected_members

        test_results.append({
            "Test": "SHA256 and archive inventory",
            "Status": "PASS"
        })


        # TEST 3: Reopen a temporary database copy

        database_member = (

            prefix
            + "database/semiconductor_intelligence.db"
        )

        with tempfile.TemporaryDirectory() as temp_dir:

            temporary_db = (

                Path(temp_dir) / "validation.db"
            )

            temporary_db.write_bytes(

                archive.read(database_member)
            )

            with closing(sqlite3.connect(

                temporary_db.as_uri() + "?mode=ro",

                uri=True

            )) as validation_conn:

                integrity = validation_conn.execute(

                    "PRAGMA integrity_check"

                ).fetchone()[0]

                assert integrity == "ok"


                tables = validation_conn.execute("""

                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'

                """).fetchall()

                assert len(tables) == 24

                test_results.append({
                    "Test": "SQLite structural integrity",
                    "Status": "PASS"
                })


                # TEST 4: Independent regression testing

                expected_counts = {

                    "companies": 3,

                    "quarterly_financials": 115,

                    "quarterly_lineage": 1725,

                    "annual_reconciliation": 243,

                    "raw_disclosures": 8500,

                    "anomaly_evaluations": 735,

                    "economic_lag_correlations": 162,

                    "executive_intelligence": 105
                }

                for table, expected in expected_counts.items():

                    actual = validation_conn.execute(

                        f'SELECT COUNT(*) FROM "{table}"'

                    ).fetchone()[0]

                    assert actual == expected, (
                        f"Record count mismatch: {table}"
                    )


                # Verify total stored database records

                total_rows = sum(

                    validation_conn.execute(

                        'SELECT COUNT(*) FROM "'
                        + name.replace('"', '""')
                        + '"'

                    ).fetchone()[0]

                    for (name,) in tables
                )

                assert total_rows == 21192


                # Verify primary research coverage

                total, populated = validation_conn.execute("""

                    SELECT COUNT(*), COUNT(Value)

                    FROM quarterly_lineage

                    WHERE date(Quarter_End) >= '2018-01-01'

                """).fetchone()

                assert total == 1575

                assert populated == 1512

                assert populated / total == 0.96

                test_results.append({
                    "Test": "Financial data regression tests",
                    "Status": "PASS"
                })


                # TEST 5: Independently verify alert logic

                anomaly_records = validation_conn.execute("""

                    SELECT

                        Standard_Z_Flag,

                        Modified_Z_Flag,

                        IQR_Flag,

                        Methods_Available,

                        Anomaly_Score,

                        Alert_Severity

                    FROM anomaly_evaluations

                """).fetchall()

                severity_mapping = {

                    0: "NORMAL",

                    1: "WATCH",

                    2: "ELEVATED",

                    3: "HIGH_PRIORITY"
                }

                alert_count = 0

                high_priority_count = 0

                for record in anomaly_records:

                    z, mad, iqr, available, score, severity = record

                    flags = [z, mad, iqr]

                    assert all(
                        flag in (0, 1, None)
                        for flag in flags
                    )

                    assert available == sum(
                        flag is not None for flag in flags
                    )

                    if available < 3:

                        assert score is None

                        assert severity == (
                            "INSUFFICIENT_BASELINE"
                        )

                    else:

                        expected_score = sum(flags)

                        assert score == expected_score

                        assert severity == (
                            severity_mapping[expected_score]
                        )

                    if severity in [

                        "WATCH",

                        "ELEVATED",

                        "HIGH_PRIORITY"
                    ]:

                        alert_count += 1

                    if severity == "HIGH_PRIORITY":

                        high_priority_count += 1

                assert alert_count == 81

                assert high_priority_count == 24

                test_results.append({
                    "Test": "Statistical alert business logic",
                    "Status": "PASS"
                })


    return pd.DataFrame(test_results)



def run(pd, portfolio_zip_path):
    # Original notebook cell 60
    # PHASE 13A: INDEPENDENT PORTFOLIO INTEGRITY TESTING

    import zipfile
    import hashlib
    import sqlite3
    import tempfile
    import csv
    import io

    from pathlib import Path
    from contextlib import closing




    # EXECUTE INDEPENDENT VERIFICATION

    portfolio_verification_df = verify_portfolio_snapshot(

        portfolio_zip_path
    )

    print("INDEPENDENT PORTFOLIO VERIFICATION")
    print("=" * 60)

    display(portfolio_verification_df)

    assert len(portfolio_verification_df) == 5

    assert portfolio_verification_df[
        "Status"
    ].eq("PASS").all()

    print("\nFiles independently verified: 31")

    print("SQL tables verified: 24")

    print("Database records verified: 21,192")

    print("Statistical evaluations checked: 735")

    print("Original portfolio archive remains unchanged.")

    print("\nALL PORTFOLIO VERIFICATION TESTS PASSED")

    print("PHASE 13A: COMPLETE")

    return {'portfolio_verification_df': portfolio_verification_df, 'verify_portfolio_snapshot': verify_portfolio_snapshot}
