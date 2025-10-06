"""Helper plotting and file utilities."""

import logging
import os
import matplotlib.pyplot as plt
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def plot_timeseries(df: pd.DataFrame, city: str, out_dir: str = "outputs/timeseries") -> str:
    """
    Plot temperature and precipitation time series for a city.
    Saves as PNG and returns file path. If no plottable data, returns empty string.
    """
    os.makedirs(out_dir, exist_ok=True)
    if df is None or df.empty:
        logging.info(f"No data to plot for {city}")
        return ""

    # Only plot columns that exist and contain non-NaN values
    plotted = False
    fig, ax = plt.subplots(figsize=(8, 3))
    if "T2M" in df.columns and df["T2M"].notna().any():
        ax.plot(df.index, df["T2M"], label="Temperature (°C)", linewidth=1)
        plotted = True
    if "PRECTOT" in df.columns and df["PRECTOT"].notna().any():
        ax.plot(df.index, df["PRECTOT"], label="Precipitation (mm)", linewidth=1)
        plotted = True

    if not plotted:
        plt.close(fig)
        logging.info(f"No plottable columns for {city}")
        return ""

    ax.legend(fontsize=8)
    ax.set_title(f"{city} — Climate time series")
    ax.set_xlabel("Date")
    plt.tight_layout()

    path = f"{out_dir}/{city.replace(' ', '_')}_timeseries.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    logging.info(f"Saved timeseries for {city} -> {path}")
    return path
