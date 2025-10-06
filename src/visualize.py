"""Interactive Folium map creation and saving results CSV."""

import logging
import os
from typing import Optional
import folium
from folium.plugins import HeatMap
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def _color_from_score(score: float) -> str:
    if score >= 0.7:
        return "darkred"
    if score >= 0.5:
        return "orange"
    return "green"


def create_map(stats_df: pd.DataFrame, risk_series: pd.Series, output_html: str = "outputs/climate_risk_map.html") -> Optional[folium.Map]:
    """Create interactive Folium map with markers and a heatmap."""
    if stats_df is None or stats_df.empty:
        logging.error("Stats DataFrame is empty — nothing to visualize.")
        return None

    mean_lat, mean_lon = stats_df["lat"].mean(), stats_df["lon"].mean()
    m = folium.Map(location=[mean_lat, mean_lon], zoom_start=3, tiles="CartoDB positron")

    for city in stats_df.index:
        lat, lon = float(stats_df.loc[city, "lat"]), float(stats_df.loc[city, "lon"])
        score = float(risk_series.get(city, 0) or 0)
        color = _color_from_score(score)

        png_path = f"outputs/timeseries/{city.replace(' ', '_')}_timeseries.png"
        if os.path.exists(png_path):
            link_html = f"<a href='{png_path}' target='_blank'>View time series</a>"
        else:
            link_html = "No plot available"

        popup_html = f"""
        <b>{city}</b><br/>
        Risk score: {score:.2f}<br/>
        Mean temp: {stats_df.loc[city].get('t_mean', float('nan')):.1f} °C<br/>
        Mean precip: {stats_df.loc[city].get('p_mean', float('nan')):.2f} mm<br/>
        {link_html}
        """

        folium.CircleMarker(
            location=[lat, lon],
            radius=8,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=folium.Popup(popup_html, max_width=300),
        ).add_to(m)

    heat_data = [[float(r["lat"]), float(r["lon"]), float(risk_series.get(c, 0) or 0)] for c, r in stats_df.iterrows()]
    HeatMap(heat_data, radius=25, blur=15, max_zoom=1).add_to(m)

    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    m.save(output_html)
    logging.info(f"Map saved to {output_html}")
    return m


def save_results_csv(stats_df: pd.DataFrame, risk_series: pd.Series, out_path: str = "outputs/results.csv") -> str:
    """Save results DataFrame with risk scores to CSV."""
    if stats_df is None or stats_df.empty:
        raise ValueError("No stats to save.")
    df = stats_df.copy()
    df["risk_score"] = risk_series
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path)
    logging.info(f"Results saved to {out_path}")
    return out_path
