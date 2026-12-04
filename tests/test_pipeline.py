"""Synthetic unit tests and full snapshot regression tests."""
from pathlib import Path
from contextlib import closing
import sqlite3
import zipfile
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from main import run_pipeline
from src.statistical_analytics import calculate_descriptive_statistics, calculate_mad
from src.economic_intelligence import load_fred_series_v2
from src.verification import verify_portfolio_snapshot

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'reference' / 'original_snapshot.zip'

@pytest.fixture(scope='session')
def rebuilt(tmp_path_factory):
    return run_pipeline(ROOT / 'source_data', tmp_path_factory.mktemp('rebuild'))

@pytest.fixture(scope='session')
def original_db(tmp_path_factory):
    path = tmp_path_factory.mktemp('reference') / 'original.db'
    with zipfile.ZipFile(REFERENCE) as archive:
        member, = [name for name in archive.namelist() if name.endswith('/database/semiconductor_intelligence.db')]
        path.write_bytes(archive.read(member))
    return path

def test_descriptive_statistics():
    stats = calculate_descriptive_statistics(pd.Series([1, 2, 3, np.nan]))
    assert stats['Observations'] == 3
    assert stats['Missing'] == 1
    assert stats['Mean'] == 2
    assert stats['Sample_Variance'] == 1
    assert stats['Sample_Std_Dev'] == 1
    assert stats['IQR'] == 1

def test_mad_robust_to_extreme_value():
    assert calculate_mad(np.array([1, 2, 3, 4, 100])) == 1

def test_fred_loader_normalizes_headers(tmp_path):
    path = tmp_path / 'data.csv'
    path.write_text(' observation_date , ipg3344s\n2024-01-01,100\n2024-02-01,.\n')
    frame = load_fred_series_v2(path, 'IPG3344S', 'Output')
    assert list(frame['Month'].astype(str)) == ['2024-01', '2024-02']
    assert frame['Output'].iloc[0] == 100
    assert pd.isna(frame['Output'].iloc[1])

def test_fred_loader_rejects_duplicate_months(tmp_path):
    path = tmp_path / 'data.csv'
    path.write_text('DATE,IPG3344S\n2024-01-01,100\n2024-01-15,101\n')
    with pytest.raises(AssertionError):
        load_fred_series_v2(path, 'IPG3344S', 'Output')

def test_original_archive():
    assert verify_portfolio_snapshot(REFERENCE)['Status'].eq('PASS').all()

def test_rebuilt_archive(rebuilt):
    assert rebuilt['portfolio_verification_df']['Status'].eq('PASS').all()

def test_dashboard_export(rebuilt):
    html = (rebuilt['portfolio_root'] / 'dashboard/index.html').read_text()
    assert html.count('class="plotly-graph-div"') == 6
    assert 'Research Methodology and Limitations' in html
    assert '0.862' in html

TABLES = ['annual_reconciliation','anomaly_evaluations','autocorrelations','canonical_observations','capital_efficiency','companies','descriptive_statistics','disclosure_audit','economic_financial','economic_lag_correlations','economic_monthly','economic_quarterly','economic_source_audit','executive_intelligence','financial_kpis','fiscal_calendar','peer_correlations','quarterly_financials','quarterly_lineage','raw_disclosures','revenue_growth','rolling_peer_correlations','rolling_statistics','source_disclosures','ttm_analysis']

@pytest.mark.parametrize('table', TABLES)
def test_snapshot_table_regression(table, original_db, rebuilt):
    order = 'Ticker, Fiscal_Year, Fiscal_Quarter' if table == 'executive_intelligence' else 'rowid'
    query = f'SELECT * FROM "{table}" ORDER BY {order}'
    with closing(sqlite3.connect(original_db.as_uri() + '?mode=ro', uri=True)) as original, closing(sqlite3.connect(rebuilt['integrated_db_path'].as_uri() + '?mode=ro', uri=True)) as new:
        a = pd.read_sql_query(query, original)
        b = pd.read_sql_query(query, new)
    assert_frame_equal(a, b, check_dtype=False, rtol=1e-10, atol=1e-10)
