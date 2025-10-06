"""
End-to-end runner: fetch data, compute risk scores,
generate time series plots, save results and map.

Usage:
    python quick_run.py                # uses default start 2020-01-01 and end=today
    python quick_run.py --start 2018-01-01 --end 2023-12-31
"""

import argparse
import logging
import os
import pickle
from datetime import datetime
from src.fetch_data import fetch_all_from_cities
from src.calculate_risk import build_stats, compute_risk_score
from src.visualize import create_map, save_results_csv
from src.utils import plot_timeseries

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def parse_args():
    p = argparse.ArgumentParser(description="Quick run City Climate Risk Explorer")
    p.add_argument("--start", type=str, default="2020-01-01", help="Start date YYYY-MM-DD")
    p.add_argument("--end", type=str, default=None, help="End date YYYY-MM-DD (default: today)")
    p.add_argument("--cities", type=str, default="data/cities.csv", help="Path to cities CSV")
    return p.parse_args()


def main():
    args = parse_args()
    start = args.start
    end = args.end or datetime.utcnow().strftime("%Y-%m-%d")
    cache_path = "outputs/fetched_data.pkl"

    try:
        os.makedirs("outputs", exist_ok=True)

        # 1. Fetch or load cached data
        if not os.path.exists(cache_path):
            logging.info("Fetching data from NASA POWER (this may take a while)...")
            results = fetch_all_from_cities(args.cities, start=start, end=end)
            with open(cache_path, "wb") as f:
                pickle.dump({"results": results, "start": start, "end": end}, f)
            logging.info(f"Cached fetched data to {cache_path}")
        else:
            logging.info("Loading cached fetched data...")
            with open(cache_path, "rb") as f:
                cached = pickle.load(f)
            # If cached dates differ, warn and allow overwrite by deleting cache
            if cached.get("start") != start or cached.get("end") != end:
                logging.warning("Cached data dates differ from requested start/end. Delete outputs/fetched_data.pkl to refetch.")
            results = cached.get("results", {})

        # 2. Build stats & compute risk
        stats_df = build_stats(results)
        if stats_df.empty:
            logging.error("No valid city statistics available. Exiting.")
            return
        risk = compute_risk_score(stats_df)

        # 3. Save time series plots
        for city, payload in results.items():
            try:
                df = payload.get("df")
                if df is None or df.empty:
                    logging.info(f"No data for {city}, skipping plot.")
                    continue
                plot_timeseries(df.tail(365), city)
            except Exception as e:
                logging.warning(f"Failed to plot {city}: {e}")

        # 4. Save CSV and map
        save_results_csv(stats_df, risk, out_path="outputs/results.csv")
        create_map(stats_df, risk, output_html="outputs/climate_risk_map.html")

        logging.info("Analysis complete! Open outputs/climate_risk_map.html to explore results.")

    except Exception as e:
        logging.exception(f"Error during full pipeline execution: {e}")


if __name__ == "__main__":
    main()
