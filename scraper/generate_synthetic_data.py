# scraper/generate_synthetic_data.py
# FairRent — Synthetic Training Data Generator
# Creates realistic rental listings for Emilia-Romagna
# Based on: Agenzia delle Entrate OMI data, Idealista market reports 2023-2024
# Author: Simran Vishnoi | GitHub: Simran-2400

import numpy as np
import pandas as pd
from pathlib import Path
import random

# ── Seed for reproducibility ───────────────────────────────────────────────────
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

DATA_DIR    = Path(__file__).parent.parent / "data"
CLEANED_DIR = DATA_DIR / "cleaned"

# ── Market parameters (source: OMI 2024, Idealista.it, Immobiliare.it reports) ─

CITY_PARAMS = {
    "Parma": {
        "base_price_per_sqm": 9.5,   # €/m²/month (50m² apt median)
        "price_std_pct":      0.22,   # market spread
        "avg_size":           62,
        "size_std":           22,
        "n_listings":         280,    # synthetic listings to generate
    },
    "Bologna": {
        "base_price_per_sqm": 13.8,
        "price_std_pct":      0.25,
        "avg_size":           58,
        "size_std":           20,
        "n_listings":         320,
    },
    "Modena": {
        "base_price_per_sqm": 9.2,
        "price_std_pct":      0.20,
        "avg_size":           65,
        "size_std":           24,
        "n_listings":         180,
    },
    "Reggio Emilia": {
        "base_price_per_sqm": 8.2,
        "price_std_pct":      0.18,
        "avg_size":           68,
        "size_std":           25,
        "n_listings":         140,
    },
    "Piacenza": {
        "base_price_per_sqm": 7.8,
        "price_std_pct":      0.18,
        "avg_size":           70,
        "size_std":           26,
        "n_listings":         120,
    },
    "Ferrara": {
        "base_price_per_sqm": 7.2,
        "price_std_pct":      0.17,
        "avg_size":           72,
        "size_std":           28,
        "n_listings":         110,
    },
    "Ravenna": {
        "base_price_per_sqm": 7.5,
        "price_std_pct":      0.18,
        "avg_size":           70,
        "size_std":           26,
        "n_listings":         120,
    },
}

# Neighbourhood price multipliers for Parma
PARMA_HOOD_MULT = {
    "Centro Storico":      1.28,
    "Oltretorrente":       1.12,
    "Università / Campus": 1.18,
    "Cittadella":          1.06,
    "San Leonardo":        0.96,
    "Pablo":               0.90,
    "Montanara":           0.95,
    "Vigatto":             1.00,
    "Barriera Bixio":      0.84,
    "Golese":              0.87,
    "San Pancrazio":       0.93,
    "Cortile San Martino": 0.88,
}

BOLOGNA_HOODS  = ["Centro Storico","San Donato","Navile","Porto-Saragozza","Reno","Savena","Mazzini","Borgo Panigale"]
GENERIC_HOODS  = ["Centro","Nord","Sud","Est","Ovest","Periferia","Semicentro"]

# Energy class distribution (realistic Italian market mix)
ENERGY_CLASSES  = ["A4","A3","A2","A1","B","C","D","E","F","G"]
ENERGY_WEIGHTS  = [0.03, 0.04, 0.05, 0.06, 0.10, 0.18, 0.20, 0.16, 0.11, 0.07]

# Energy class impact on price
ENERGY_IMPACT = {
    "A4": +0.08, "A3": +0.08, "A2": +0.05, "A1": +0.05,
    "B":  +0.03, "C":  +0.00, "D":  -0.04,
    "E":  -0.08, "F":  -0.12, "G":  -0.15,
}

HEATING_TYPES = ["Autonomous (gas)","Centralised","Heat pump","District heating","Electric"]


# ── Core price formula (matches mock_model.py logic + noise) ──────────────────

def _compute_price(
    S_city, S_neighbourhood, V_size, V_floor,
    V_furnished, V_balcony, V_parking, V_elevator,
    V_near_uni, V_ac, S_energy
) -> float:
    """Compute a realistic rent price with controlled market noise."""
    import math

    V_p  = CITY_PARAMS[S_city]
    V_base_50 = V_p["base_price_per_sqm"] * 50

    # Size scaling (sqrt dampening)
    V_price = V_base_50 * math.sqrt(V_size / 50)

    # Neighbourhood multiplier
    if S_city == "Parma":
        V_mult = PARMA_HOOD_MULT.get(S_neighbourhood, 1.0)
    elif S_neighbourhood == "Centro Storico":
        V_mult = 1.22
    else:
        V_mult = np.random.uniform(0.85, 1.15)
    V_price *= V_mult

    # Amenity premiums
    if V_furnished:  V_price *= 1.15
    if V_balcony:    V_price *= 1.05
    if V_parking:    V_price *= 1.08
    if V_elevator:   V_price *= 1.05
    if V_near_uni:   V_price *= 1.10
    if V_ac:         V_price *= 1.04

    # Energy class
    V_price *= (1 + ENERGY_IMPACT.get(S_energy, 0))

    # Floor adjustment
    if V_floor == 0:   V_price *= 0.97
    elif V_floor >= 4: V_price *= 1.04

    # Market noise — realistic variation around formula price
    V_noise = np.random.normal(1.0, V_p["price_std_pct"] * 0.5)
    V_price *= V_noise

    return round(max(150, V_price), 0)


# ── Generate one city ─────────────────────────────────────────────────────────

def _generate_city(S_city: str) -> pd.DataFrame:
    V_p = CITY_PARAMS[S_city]
    V_n = V_p["n_listings"]
    V_records = []

    # Neighbourhood list
    if S_city == "Parma":
        V_hoods = list(PARMA_HOOD_MULT.keys())
        # Weight towards denser neighbourhoods
        V_hood_weights = [0.14,0.10,0.12,0.09,0.08,0.07,0.07,0.06,0.06,0.06,0.08,0.07]
    elif S_city == "Bologna":
        V_hoods = BOLOGNA_HOODS
        V_hood_weights = None
    else:
        V_hoods = GENERIC_HOODS
        V_hood_weights = None

    for _ in range(V_n):
        # Size — truncated normal
        V_size = max(18, int(np.random.normal(V_p["avg_size"], V_p["size_std"])))
        V_size = min(V_size, 250)

        # Rooms — correlated with size
        V_rooms = max(1, min(6, round(V_size / 28 + np.random.normal(0, 0.4))))

        V_floor = int(np.random.choice(
            [0,1,2,3,4,5,6,7],
            p=[0.10,0.20,0.20,0.18,0.12,0.08,0.07,0.05]
        ))

        V_hood = random.choices(V_hoods, weights=V_hood_weights)[0]

        # Near university — more likely in certain neighbourhoods
        V_near_uni = (V_hood in ["Università / Campus","Centro Storico","Oltretorrente","Centro"])
        if not V_near_uni:
            V_near_uni = random.random() < 0.12

        V_furnished  = random.random() < 0.62   # 62% furnished — typical Italian rental market
        V_balcony    = random.random() < 0.45
        V_parking    = random.random() < 0.30
        V_elevator   = random.random() < (0.65 if V_floor > 2 else 0.35)
        V_ac         = random.random() < 0.28
        V_energy     = random.choices(ENERGY_CLASSES, weights=ENERGY_WEIGHTS)[0]
        V_heating    = random.choice(HEATING_TYPES)

        V_price = _compute_price(
            S_city, V_hood, V_size, V_floor,
            V_furnished, V_balcony, V_parking, V_elevator,
            V_near_uni, V_ac, V_energy
        )

        V_records.append({
            "city":           S_city,
            "neighbourhood":  V_hood,
            "price_eur":      int(V_price),
            "size_sqm":       V_size,
            "rooms":          V_rooms,
            "floor":          V_floor,
            "furnished":      int(V_furnished),
            "balcony":        int(V_balcony),
            "parking":        int(V_parking),
            "elevator":       int(V_elevator),
            "near_university":int(V_near_uni),
            "air_conditioning":int(V_ac),
            "energy_class":   V_energy,
            "heating":        V_heating,
            "price_per_sqm":  round(V_price / V_size, 2),
            "source":         "synthetic_omi2024",
        })

    return pd.DataFrame(V_records)


# ── Main generator ─────────────────────────────────────────────────────────────

def generate_all(V_cities=None, V_save=True) -> pd.DataFrame:
    """
    Generate synthetic listings for all (or selected) cities.
    Returns combined DataFrame.
    """
    V_target = V_cities or list(CITY_PARAMS.keys())
    V_dfs = []

    for S_city in V_target:
        V_df = _generate_city(S_city)
        print(f"✅ {S_city}: {len(V_df)} listings | "
              f"avg €{V_df['price_eur'].mean():.0f} | "
              f"median €{V_df['price_eur'].median():.0f}")
        V_dfs.append(V_df)

    V_master = pd.concat(V_dfs, ignore_index=True)

    if V_save:
        CLEANED_DIR.mkdir(parents=True, exist_ok=True)
        V_path = CLEANED_DIR / "listings_clean.csv"
        V_master.to_csv(V_path, index=False)
        print(f"\n💾 Saved → {V_path}")
        print(f"   Total listings : {len(V_master)}")
        print(f"   Ready for Phase 3 — ML model training!")

    return V_master


# ── CLI ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  FairRent — Synthetic Dataset Generator")
    print("  Based on OMI 2024 + Idealista market data")
    print("=" * 55 + "\n")
    V_df = generate_all()
    print(f"\n📊 Dataset preview:")
    print(V_df[["city","neighbourhood","price_eur","size_sqm","rooms","furnished"]].head(10).to_string(index=False))
