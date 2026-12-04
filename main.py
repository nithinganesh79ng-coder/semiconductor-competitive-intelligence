"""Rebuild the research snapshot from local SEC/FRED files."""
import argparse
import inspect
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from src import financial_etl, database, financial_analytics, statistical_analytics, economic_intelligence, dashboard, package, verification

STAGES = (financial_etl, database, financial_analytics, statistical_analytics, economic_intelligence, dashboard, package, verification)

def run_pipeline(source_dir, work_dir):
    source_dir = Path(source_dir).resolve()
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    state = {"source_dir": source_dir, "work_dir": work_dir}
    try:
        for stage in STAGES:
            print(f"\n=== {stage.__name__} ===")
            kwargs = {name: state[name] for name in inspect.signature(stage.run).parameters}
            state.update(stage.run(**kwargs))
        return {key: state[key] for key in ("portfolio_zip_path", "integrated_db_path", "portfolio_root", "portfolio_verification_df")}
    finally:
        if "conn_v2" in state:
            state["conn_v2"].close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=Path(__file__).parent / "source_data")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "build")
    args = parser.parse_args()
    result = run_pipeline(args.source_dir, args.output_dir)
    print("REBUILT ARCHIVE:", result["portfolio_zip_path"])
