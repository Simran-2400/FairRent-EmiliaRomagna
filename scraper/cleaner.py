# scraper/cleaner.py
# FairRent — Raw Data Cleaner & Normaliser
# Turns messy scraped CSVs into model-ready training data
# Author: Simran Vishnoi | GitHub: Simran-2400

import pandas as pd
import numpy as np
from pathlib import Path

RAW_DIR     = Path(__file__).parent.parent / "data" / "raw"
CLEANED_DIR = Path(__file__).parent.parent / "data" / "cleaned"

# ── Valid ranges (outlier filter) ─────────────────────────────────────────────
PRICE_MIN, PRICE_MAX  = 150, 4000     # €/month
SIZE_MIN,  SIZE_MAX   = 18,  300      # m²
FLOOR_MAX             = 30

VALID_ENERGY = {"A4","A3","A2","A1","B","C","D","E","F","G"}

CITY_LIST = [
    "Parma","Bologna","Modena","Reggio Emilia","Piacenza","Ferrara","Ravenna"
]


def load_raw_csvs() -> pd.DataFrame:
    """Load and concatenate all raw CSVs from data/raw/."""
    V_files = list(RAW_DIR.glob("*.csv"))
    if not V_files:
        raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")
    V_dfs = [pd.read_csv(f) for f in V_files]
    return pd.concat(V_dfs, ignore_index=True)


def clean(V_df: pd.DataFrame) -> pd.DataFrame:
    """
    Full cleaning pipeline. Steps:
      1. Deduplicate by listing URL
      2. Cast & coerce types
      3. Filter outlier prices and sizes
      4. Fill missing values with city medians
      5. Normalise boolean columns
      6. Add derived features (price_per_sqm, floor_band)
      7. Reset index
    """
    S_df = V_df.copy()
    print(f"📥 Raw rows: {len(S_df)}")

    # ── 1. Deduplicate ────────────────────────────────────────────────────────
    if "listing_url" in S_df.columns:
        S_df = S_df.drop_duplicates(subset="listing_url", keep="first")
    print(f"   After dedup: {len(S_df)}")

    # ── 2. Type coercion ──────────────────────────────────────────────────────
    S_df["price_eur"]  = pd.to_numeric(S_df["price_eur"],  errors="coerce")
    S_df["size_sqm"]   = pd.to_numeric(S_df["size_sqm"],   errors="coerce")
    S_df["rooms"]      = pd.to_numeric(S_df["rooms"],       errors="coerce")
    S_df["floor"]      = pd.to_numeric(S_df["floor"],       errors="coerce")
    S_df["bathrooms"]  = pd.to_numeric(S_df.get("bathrooms", pd.Series()), errors="coerce")

    # ── 3. Filter outliers ────────────────────────────────────────────────────
    S_df = S_df[
        S_df["price_eur"].between(PRICE_MIN, PRICE_MAX, inclusive="both") &
        S_df["size_sqm"].between(SIZE_MIN,  SIZE_MAX,  inclusive="both")
    ]
    print(f"   After outlier filter: {len(S_df)}")

    # ── 4. Fill missing numeric values with city medians ──────────────────────
    for S_col in ["rooms", "floor", "bathrooms"]:
        if S_col in S_df.columns:
            S_df[S_col] = S_df.groupby("city")[S_col].transform(
                lambda x: x.fillna(x.median())
            )
            # Global fallback if city group has all NaN
            S_df[S_col] = S_df[S_col].fillna(S_df[S_col].median())

    # ── 5. Normalise booleans ─────────────────────────────────────────────────
    for S_col in ["furnished", "balcony", "parking", "elevator"]:
        if S_col in S_df.columns:
            S_df[S_col] = S_df[S_col].map(
                {True: 1, False: 0, "True": 1, "False": 0,
                 "yes": 1, "no": 0, 1: 1, 0: 0}
            ).fillna(0).astype(int)

    # ── 6. Normalise energy class ─────────────────────────────────────────────
    if "energy_class" in S_df.columns:
        S_df["energy_class"] = (
            S_df["energy_class"]
            .str.upper()
            .str.strip()
            .where(S_df["energy_class"].str.upper().isin(VALID_ENERGY), other="C")
        )
        S_df["energy_class"] = S_df["energy_class"].fillna("C")

    # ── 7. Normalise city names ───────────────────────────────────────────────
    if "city" in S_df.columns:
        S_df["city"] = S_df["city"].str.strip().str.title()

    # ── 8. Derived features ───────────────────────────────────────────────────
    S_df["price_per_sqm"] = (S_df["price_eur"] / S_df["size_sqm"]).round(2)

    S_df["floor_band"] = pd.cut(
        S_df["floor"].fillna(2),
        bins=[-1, 0, 2, 5, 100],
        labels=["ground", "low", "mid", "high"],
    )

    # ── 9. Drop rows still missing price or size ──────────────────────────────
    S_df = S_df.dropna(subset=["price_eur", "size_sqm"])

    # ── 10. Clean index ───────────────────────────────────────────────────────
    S_df = S_df.reset_index(drop=True)
    print(f"✅ Clean rows: {len(S_df)}")
    return S_df


def save_clean(V_df: pd.DataFrame, S_filename: str = "listings_clean.csv") -> Path:
    """Save cleaned DataFrame to data/cleaned/."""
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    V_path = CLEANED_DIR / S_filename
    V_df.to_csv(V_path, index=False)
    print(f"💾 Saved clean data → {V_path}")
    return V_path


def get_summary(V_df: pd.DataFrame) -> dict:
    """Return a summary dict for display in the Streamlit UI."""
    return {
        "total_listings":    len(V_df),
        "cities_covered":    V_df["city"].nunique() if "city" in V_df.columns else 0,
        "price_mean":        round(V_df["price_eur"].mean(), 0),
        "price_median":      round(V_df["price_eur"].median(), 0),
        "price_min":         int(V_df["price_eur"].min()),
        "price_max":         int(V_df["price_eur"].max()),
        "avg_size_sqm":      round(V_df["size_sqm"].mean(), 1),
        "pct_furnished":     round(V_df["furnished"].mean() * 100, 1) if "furnished" in V_df.columns else None,
        "per_city":          V_df.groupby("city")["price_eur"].agg(["count","median"]).to_dict(),
    }
