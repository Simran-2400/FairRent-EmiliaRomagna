# utils/mock_model.py
# FairRent Emilia-Romagna — Placeholder Prediction Engine
# Will be replaced by trained Random Forest / XGBoost model in Phase 2
# Author: Simran Vishnoi

import math
from utils.reference_data import (
    CITY_BASE_RENT,
    NEIGHBORHOOD_MULTIPLIER,
    ENERGY_CLASS_IMPACT,
)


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
    Formula-based fair rent estimator.
    Returns predicted price and a breakdown of adjustments.

    NOTE: This is a deterministic placeholder.
          Phase 2 will load a trained sklearn/XGBoost model from model/fairrent_model.pkl
    """

    # ── 1. Base price for a 50m² unit in this city ───────────────────────────
    V_base_50sqm = CITY_BASE_RENT.get(S_city, 500)

    # ── 2. Scale by size (not linear — use sqrt dampening like real market) ──
    V_size_factor = math.sqrt(S_size_sqm / 50)
    V_size_adjusted = V_base_50sqm * V_size_factor

    # ── 3. Neighbourhood multiplier ──────────────────────────────────────────
    V_neighbourhood_mult = NEIGHBORHOOD_MULTIPLIER.get(S_neighborhood, 1.00)
    V_after_neighbourhood = V_size_adjusted * V_neighbourhood_mult

    # ── 4. Amenity premiums ───────────────────────────────────────────────────
    V_amenity_total_pct = 0.0
    V_breakdown = {}

    if S_furnished:
        V_amenity_total_pct += 0.15
        V_breakdown["Furnished"] = +0.15
    if S_balcony:
        V_amenity_total_pct += 0.05
        V_breakdown["Balcony / Terrace"] = +0.05
    if S_parking:
        V_amenity_total_pct += 0.08
        V_breakdown["Parking"] = +0.08
    if S_elevator:
        V_amenity_total_pct += 0.05
        V_breakdown["Elevator"] = +0.05
    if S_near_university:
        V_amenity_total_pct += 0.10
        V_breakdown["Near University"] = +0.10
    if S_air_conditioning:
        V_amenity_total_pct += 0.04
        V_breakdown["Air Conditioning"] = +0.04

    # ── 5. Energy class ───────────────────────────────────────────────────────
    V_energy_impact = ENERGY_CLASS_IMPACT.get(S_energy_class, 0.0)
    if V_energy_impact != 0:
        V_breakdown[f"Energy Class {S_energy_class}"] = V_energy_impact
    V_amenity_total_pct += V_energy_impact

    # ── 6. Floor adjustment ───────────────────────────────────────────────────
    if S_floor == 0:
        V_floor_adj = -0.03
        V_breakdown["Ground Floor"] = -0.03
    elif S_floor >= 4:
        V_floor_adj = +0.04
        V_breakdown[f"High Floor ({S_floor})"] = +0.04
    else:
        V_floor_adj = 0.0

    V_amenity_total_pct += V_floor_adj

    # ── 7. Final price ────────────────────────────────────────────────────────
    V_predicted = V_after_neighbourhood * (1 + V_amenity_total_pct)
    V_predicted = round(V_predicted, 0)

    # ── 8. Price per m² ───────────────────────────────────────────────────────
    V_price_per_sqm = round(V_predicted / S_size_sqm, 2)

    # ── 9. Confidence range (±10% for now, will be model's std in Phase 2) ───
    V_low  = round(V_predicted * 0.90, 0)
    V_high = round(V_predicted * 1.10, 0)

    return {
        "predicted_rent":     int(V_predicted),
        "price_per_sqm":      V_price_per_sqm,
        "range_low":          int(V_low),
        "range_high":         int(V_high),
        "base_city_price":    int(V_base_50sqm),
        "neighbourhood_mult": V_neighbourhood_mult,
        "amenity_breakdown":  V_breakdown,   # dict of label → pct_adjustment
    }


def get_verdict(V_predicted: int, V_quoted: int) -> dict:
    """
    Compare a quoted rent against the predicted fair rent.
    Returns verdict label, colour, and percentage difference.
    """
    V_diff_pct = ((V_quoted - V_predicted) / V_predicted) * 100

    if V_diff_pct > 12:
        return {
            "label":   "⚠️  Overpriced",
            "detail":  f"You're being charged {abs(V_diff_pct):.1f}% above fair market value.",
            "colour":  "#E74C3C",
            "bg":      "#FDEDEC",
            "border":  "#E74C3C",
            "diff_pct": round(V_diff_pct, 1),
        }
    elif V_diff_pct < -10:
        return {
            "label":   "✅  Great Deal",
            "detail":  f"This rent is {abs(V_diff_pct):.1f}% below market — grab it.",
            "colour":  "#27AE60",
            "bg":      "#EAFAF1",
            "border":  "#27AE60",
            "diff_pct": round(V_diff_pct, 1),
        }
    else:
        return {
            "label":   "✔  Fair Price",
            "detail":  f"This rent is within {abs(V_diff_pct):.1f}% of the market rate.",
            "colour":  "#2E86C1",
            "bg":      "#EBF5FB",
            "border":  "#2E86C1",
            "diff_pct": round(V_diff_pct, 1),
        }
