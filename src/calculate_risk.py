"""Functions to summarize climate data and compute a Climate Risk Score."""

import numpy as np
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def summarize_df(df: pd.DataFrame) -> dict:
    """Return summary stats (mean, max, sum) for each key parameter."""
    if df is None or df.empty:
        return {}

    s = {}
    if "T2M" in df:
        s["t_mean"] = df["T2M"].mean()
        s["t_max"] = df["T2M"].max()
    if "PRECTOTCORR" in df:
        s["p_mean"] = df["PRECTOTCORR"].mean()
        s["p_sum"] = df["PRECTOTCORR"].sum()
    if "ALLSKY_SFC_SW_DWN" in df:
        s["solar_mean"] = df["ALLSKY_SFC_SW_DWN"].mean()
    return s


def normalize(series: np.ndarray) -> np.ndarray:
    """Min-max normalize to [0,1], handling NaNs robustly."""
    series = np.array(series, dtype=float)
    if len(series) == 0 or np.all(np.isnan(series)):
        return np.zeros_like(series)
    minv, maxv = np.nanmin(series), np.nanmax(series)
    return np.zeros_like(series) if maxv == minv else (series - minv) / (maxv - minv)


def compute_risk_score(stats_df: pd.DataFrame) -> pd.Series:
    """
    Compute a composite Climate Risk Score:
      - Higher temperature → higher risk
      - Higher precipitation → higher risk
      - Lower solar radiation → higher risk
    """
    if stats_df is None or stats_df.empty:
        logging.error("Stats DataFrame is empty — cannot compute risk scores.")
        return pd.Series(dtype=float)

    df = stats_df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        df[col + "_norm"] = normalize(df[col].values)

    t = df.get("t_mean_norm", pd.Series(0, index=df.index))
    p = df.get("p_mean_norm", pd.Series(0, index=df.index))
    s = df.get("solar_mean_norm", pd.Series(0, index=df.index))

    return 0.5 * t + 0.4 * p + 0.1 * (1 - s)


def build_stats(results_dict: dict) -> pd.DataFrame:
    """Aggregate summary stats for each city into a DataFrame."""
    if not results_dict:
        logging.error("Results dictionary is empty.")
        return pd.DataFrame()

    rows = []
    for city, payload in results_dict.items():
        df = payload.get("df")
        if df is None or df.empty:
            logging.warning(f"No data available for {city}.")
            continue

        stats = summarize_df(df)
        if not stats:
            continue

        stats.update({
            "city": payload.get("city", city),
            "lat": float(payload.get("lat", np.nan)),
            "lon": float(payload.get("lon", np.nan)),
        })
        rows.append(stats)

    if not rows:
        logging.error("No valid city statistics available.")
        return pd.DataFrame()

    return pd.DataFrame(rows).set_index("city")
