"""
Fetch daily climate parameters from the NASA POWER API for a list of cities.
Includes robust handling of missing values and optional multithreading.

This module provides two main functions:
1. fetch_city_data(...) - Fetch data for a single city.
2. fetch_all_from_cities(...) - Fetch data for multiple cities from a CSV file.

NASA POWER parameters fetched:
- T2M: Temperature at 2 meters
- PRECTOTCORR: Precipitation
- ALLSKY_SFC_SW_DWN: Solar radiation
"""

import requests
import pandas as pd
import numpy as np
import logging
from concurrent.futures import ThreadPoolExecutor

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

NASA_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

PARAMS = [
    "T2M",          # Temperature at 2 meters
    "PRECTOTCORR",  # Precipitation
    "ALLSKY_SFC_SW_DWN"  # Solar radiation
]

def fetch_city_data(city: str, lat: float, lon: float, start: str = "2020-01-01", end: str = None) -> dict | None:
    """
    Fetch daily NASA POWER climate data for a single city.

    Args:
        city (str): Name of the city (used for logging and result dict).
        lat (float): Latitude of the city.
        lon (float): Longitude of the city.
        start (str): Start date in "YYYY-MM-DD" format (default: "2020-01-01").
        end (str): End date in "YYYY-MM-DD" format (default: today).

    Returns:
        dict: {
            "city": str,
            "lat": float,
            "lon": float,
            "df": pd.DataFrame of daily climate data
        } or None if no valid data.
    """
    if end is None:
        end = pd.Timestamp.now().strftime("%Y-%m-%d")

    try:
        # Build API request parameters
        params = {
            "latitude": lat,
            "longitude": lon,
            "start": start.replace("-", ""),
            "end": end.replace("-", ""),
            "parameters": ",".join(PARAMS),
            "community": "RE",
            "format": "JSON"
        }

        r = requests.get(NASA_URL, params=params, timeout=30)
        r.raise_for_status()

        data = r.json().get("properties", {}).get("parameter", {})
        if not data:
            logging.error(f"No data returned for {city}. Check coordinates or date range.")
            return None

        # Convert data to DataFrame
        df = pd.DataFrame(data)
        df.index = pd.to_datetime(df.index, format="%Y%m%d", errors="coerce")
        df.index.name = "date"

        # Replace NASA missing values (-999/-9999) with NaN
        df.replace([-999, -9999, -999.0, -9999.0], np.nan, inplace=True)

        # Ensure all columns are numeric
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # Remove rows with all NaN values
        df.dropna(how="all", inplace=True)

        if df.empty:
            logging.warning(f"No valid data for {city} ({lat},{lon})")
            return None

        return {"city": city, "lat": lat, "lon": lon, "df": df}

    except Exception as e:
        logging.error(f"Error fetching data for {city}: {e}")
        return None


def fetch_all_from_cities(csv_path: str, start: str = "2020-01-01", end: str = None, max_workers: int = 3) -> dict:
    """
    Fetch NASA POWER climate data for all cities listed in a CSV file.

    Args:
        csv_path (str): Path to CSV file with columns ['city', 'lat', 'lon'].
        start (str): Start date in "YYYY-MM-DD" format.
        end (str): End date in "YYYY-MM-DD" format (default: today).
        max_workers (int): Number of parallel threads for fetching.

    Returns:
        dict: Dictionary of results keyed by city name. Each value is a dict from fetch_city_data.
    """
    if end is None:
        end = pd.Timestamp.now().strftime("%Y-%m-%d")

    # Read CSV and clean column names
    cities_df = pd.read_csv(csv_path, skipinitialspace=True)
    cities_df.columns = cities_df.columns.str.strip()  # Remove leading/trailing spaces

    results = {}

    # Fetch in parallel using ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(fetch_city_data, row["city"], row["lat"], row["lon"], start, end)
            for _, row in cities_df.iterrows()
        ]

        for fut in futures:
            res = fut.result()
            if res:
                results[res["city"]] = res
            else:
                logging.warning("Skipping city due to missing or invalid data.")

    return results