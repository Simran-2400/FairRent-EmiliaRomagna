# model/predictor.py
# FairRent — Real ML Predictor
# Loads trained model and wraps it to match app.py's existing interface
# Author: Simran Vishnoi | GitHub: Simran-2400

import pickle
import numpy as np
import pandas as pd
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "fairrent_model.pkl"

# Cache the loaded model so we don't reload on every prediction
_V_model_cache = None


def _load_model():
    global _V_model_cache
    if _V_model_cache is None:
        with open(MODEL_PATH, "rb") as f:
            _V_model_cache = pickle.load(f)
    return _V_model_cache


def model_is_trained() -> bool:
    """Check if the trained model file exists."""
    return MODEL_PATH.exists()


def predict_fair_rent(
    S_city: str,
    S_neighborhood: str,
    S_size_sqm: float,
    S_rooms: int,
    S_floor: int,
    S_furnished: bool,
    S_balcony: bool,
    S_parking: bool,
    S_elevator: bool,
    S_near_university: bool,
    S_air_conditioning: bool,
    S_energy_class: str,
    S_heating: str,
) -> dict:
    """
    Predict fair rent using the trained ML model.
    Returns same dict format as mock_model.py so app.py needs no changes.
    """

    # ── Build input DataFrame ─────────────────────────────────────────────────
    V_input = pd.DataFrame([{
        "size_sqm":         float(S_size_sqm),
        "rooms":            int(S_rooms),
        "floor":            int(S_floor),
        "furnished":        int(S_furnished),
        "balcony":          int(S_balcony),
        "parking":          int(S_parking),
        "elevator":         int(S_elevator),
        "near_university":  int(S_near_university),
        "air_conditioning": int(S_air_conditioning),
        "energy_class":     S_energy_class,
        "city":             S_city,
        "neighbourhood":    S_neighborhood,
        "heating":          S_heating,
    }])

    # ── Predict ───────────────────────────────────────────────────────────────
    V_bundle   = _load_model()
    V_pipeline = V_bundle["pipeline"]
    V_predicted = float(V_pipeline.predict(V_input)[0])
    V_predicted = max(150, round(V_predicted, 0))

    # ── Confidence interval from eval metrics ────────────────────────────────
    V_mae = V_bundle["eval_metrics"].get("mae", 60)
    V_low = max(100, round(V_predicted - V_mae * 1.5))
    V_high = round(V_predicted + V_mae * 1.5)

    # ── Amenity breakdown for price drivers chart ─────────────────────────────
    V_breakdown = {}
    if S_furnished:        V_breakdown["Furnished"]         = +0.15
    if S_balcony:          V_breakdown["Balcony / Terrace"] = +0.05
    if S_parking:          V_breakdown["Parking"]           = +0.08
    if S_elevator:         V_breakdown["Elevator"]          = +0.05
    if S_near_university:  V_breakdown["Near University"]   = +0.10
    if S_air_conditioning: V_breakdown["Air Conditioning"]  = +0.04

    V_energy_impacts = {
        "A4":+0.08,"A3":+0.08,"A2":+0.05,"A1":+0.05,
        "B": +0.03,"C": 0.00, "D":-0.04,
        "E": -0.08,"F":-0.12, "G":-0.15,
    }
    V_ei = V_energy_impacts.get(S_energy_class, 0)
    if V_ei != 0:
        V_breakdown[f"Energy {S_energy_class}"] = V_ei

    if S_floor == 0:     V_breakdown["Ground Floor"]            = -0.03
    elif S_floor >= 4:   V_breakdown[f"High Floor ({S_floor})"] = +0.04

    return {
        "predicted_rent":     int(V_predicted),
        "price_per_sqm":      round(V_predicted / S_size_sqm, 2),
        "range_low":          int(V_low),
        "range_high":         int(V_high),
        "base_city_price":    int(V_predicted),
        "neighbourhood_mult": 1.0,
        "amenity_breakdown":  V_breakdown,
        "model_mae":          round(V_mae, 1),
        "model_r2":           round(V_bundle["eval_metrics"].get("r2", 0), 3),
    }


def get_verdict(V_predicted: int, V_quoted: int) -> dict:
    """Same interface as mock_model.py — no changes needed in app.py."""
    V_diff_pct = ((V_quoted - V_predicted) / V_predicted) * 100
    if V_diff_pct > 12:
        return {"label":"⚠️  Overpriced",  "detail":f"Charged {abs(V_diff_pct):.1f}% above market.",
                "colour":"#E74C3C","bg":"#FDEDEC","border":"#E74C3C","diff_pct":round(V_diff_pct,1)}
    elif V_diff_pct < -10:
        return {"label":"✅  Great Deal",  "detail":f"This is {abs(V_diff_pct):.1f}% below market — grab it.",
                "colour":"#27AE60","bg":"#EAFAF1","border":"#27AE60","diff_pct":round(V_diff_pct,1)}
    else:
        return {"label":"✔  Fair Price",   "detail":f"Within {abs(V_diff_pct):.1f}% of market rate.",
                "colour":"#2E86C1","bg":"#EBF5FB","border":"#2E86C1","diff_pct":round(V_diff_pct,1)}
