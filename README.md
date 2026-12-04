# Semiconductor Competitive Intelligence & Automated Data Pipeline

Independent portfolio research | Python · SQLite · pandas · NumPy · Plotly · applied statistics
[![Live Dashboard](https://img.shields.io/badge/Live_Dashboard-View_Analytics-198F78?style=for-the-badge)](https://nithinganesh79ng-coder.github.io/semiconductor-competitive-intelligence/dashboard/)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-24_Tables-003B57?style=flat-square)
![Tests](https://img.shields.io/badge/Snapshot_Tests-32_Passed-brightgreen?style=flat-square)

## Explore the project

- [Live Interactive Dashboard](https://nithinganesh79ng-coder.github.io/semiconductor-competitive-intelligence/dashboard/)
- [Executive Research Report](reports/executive_research_report.pdf)
- [Executive Presentation](reports/executive_presentation.pptx)
- [Technical Findings](reports/executive_findings.md)
- [Automated Test Results](reports/test_results.txt)
- [SQL Analytical Queries](sql/examples.sql)

A retrospective competitive-intelligence prototype for Lam Research (LRCX), Applied Materials (AMAT) and KLA (KLAC), covering quarterly financial periods ending in 2018–2026. It extracts SEC Company Facts, normalizes fiscal periods, audits conflicting disclosures, calculates financial metrics, and integrates FRED manufacturing indicators. This is not an official company product or a production deployment.

## Start here

- Open `dashboard/index.html` in a browser for the six interactive charts and executive scorecard (offline Plotly bundle).
- Read `reports/executive_findings.md` for findings, business implications, and limitations.
- Open `database/semiconductor_intelligence.db` using SQLite; examples are in `sql/examples.sql`.

## Verified results

| Metric | Result |
|---|---:|
| Raw SEC US GAAP observations inspected | 90,617 |
| Relevant disclosures extracted | 8,500 |
| Primary financial coverage | 1,512 / 1,575 (96%) |
| Recovered financial observations, including historical buffer | 87 |
| Annual reconciliation checks that were testable and matched | 195 / 195 (183 reuse annual source) |
| SQL tables / stored rows | 24 / 21,192 |
| Executive view rows | 105 |
| Statistical monitoring evaluations | 735 (487 evaluable) |
| Alerts / high priority | 81 / 24 |
| Economic lead-lag specifications | 162 |
| Full rebuild regression comparison | 24 tables + 1 view matched |
| Automated pytest suite | 32 passed |

## Reproduce the archived snapshot

Tested with Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and Plotly 6.5.2. The original Colab versions are recorded inside the reference archive. Use Python 3.13 and a virtual environment. Installing packages requires network access; the analytical rebuild uses only local snapshots.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
python -m pytest tests/ -v
```

On Windows activate with `.venv\Scripts\activate`. Optional paths: `python main.py --source-dir source_data --output-dir build`. Run without Python's `-O` flag because the legacy pipeline uses assertions for validation. Each build creates a uniquely named output folder and archive, preserving previous artifacts. Open the new dashboard in the build folder for the regenerated version. The build does not acquire live data; hardcoded snapshot regression counts and reconciled benchmarks intentionally stop changed snapshots from being silently accepted. It is a reproducible research snapshot, not a general-purpose ingestion service.

## Architecture

| Module | Responsibility |
|---|---|
| `src/financial_etl.py` | Raw extraction, tag mapping, conflict audit, fiscal calendar, recovery and reconciliation |
| `src/database.py` | Initial relational database, indexes and integrity checks |
| `src/financial_analytics.py` | SQL growth, TTM, KPIs, DuPont and CAGR |
| `src/statistical_analytics.py` | Descriptive statistics, rolling measures, alerts, peer correlations |
| `src/economic_intelligence.py` | FRED ingestion, quarterly feature engineering, lead-lag analysis |
| `src/dashboard.py` | Standalone Plotly HTML dashboard |
| `src/package.py` | Integrated database, exports, manifest and backup |
| `src/verification.py` | Archive and database snapshot checks |

`main.py` orchestrates explicit stage inputs and outputs. Modules preserve the successful development logic, including historical recovery stages on which later stages depend. The stage functions remain relatively large; further refactoring into finer-grained functions, formal foreign keys and a generalized configuration layer is future work. Diagnostic Matplotlib charts are closed during command-line execution; the interactive HTML remains available. `notebooks/reproduce.ipynb` is a clean entry point using these modules, not a standalone Colab notebook.

## Data and methodological boundaries

- SEC Company Facts API: https://www.sec.gov/search-filings/edgar-application-programming-interfaces. Source snapshot cutoff for financial filings: 2026-12-03. AMAT's latest captured period ends 2026-07-26; LRCX and KLAC end 2026-09-27 and 2026-09-30. Data are the archived snapshot, not a claim of latest results.
- FRED: https://fred.stlouisfed.org/series/IPG3344S and https://fred.stlouisfed.org/series/CAPUTLG3344S. Two monthly U.S. manufacturing series, not global semiconductor equipment demand. Actual release dates and historical revisions are not reconstructed.
- 63 primary financial values remain missing. Some figures are derived or provisionally reconstructed, and the AMAT FY2018 adjustment uses manually entered filing benchmarks. Those primary filing pages have not been independently reverified during this refactor. Annual ties and DuPont checks establish arithmetic consistency, not source accuracy.
- Peer revenue contribution is not market share. Calendar-quarter labels are not synchronized fiscal end dates. Capital expenditure and historical net income definitions differ. KLA operating income is provisional, with limited coverage.
- Correlations are exploratory and serially dependent. The fixed YoY sample has 27 quarters through 2025 Q3; selecting the best lag among many comparisons may overfit. No causal or forecasting claim is made. Current data are not point-in-time suitable for a forecasting backtest.
- Alerts use prior eight-quarter baselines with three related methods. They indicate unusualness, not error, risk probability or statistical significance.

## Verification and distribution

`reference/original_snapshot.zip` preserves the user's supplied archive for regression comparison. Unit tests exercise known synthetic inputs; integration tests rebuild from all five source files and compare every table and executive view to the reference. Numerical comparisons use relative and absolute tolerance of 1e-10, with dtype differences allowed. The HTML structure was checked for six Plotly charts; interactive browser behavior was not independently tested in this refactor.

This repository presents an independent, AI-assisted, reproducible research prototype using archived public-source datasets. Source attribution and methodological limitations are documented above. The results do not represent an official company analysis, production deployment or validated forecasting model. Third-party data remain subject to their respective redistribution terms.
 
