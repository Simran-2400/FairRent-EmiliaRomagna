# utils/reference_data.py
# FairRent Emilia-Romagna — Reference Data
# Author: Simran Vishnoi

# ── Cities in Emilia-Romagna ─────────────────────────────────────────────────
CITIES = [
    "Parma",
    "Bologna",
    "Modena",
    "Reggio Emilia",
    "Piacenza",
    "Ferrara",
    "Ravenna",
]

# ── Neighborhoods per city ────────────────────────────────────────────────────
NEIGHBORHOODS = {
    "Parma": [
        "Centro Storico",
        "Oltretorrente",
        "San Leonardo",
        "Pablo",
        "Barriera Bixio",
        "Montanara",
        "Vigatto",
        "Golese",
        "Università / Campus",
        "Cittadella",
        "San Pancrazio",
        "Cortile San Martino",
    ],
    "Bologna": [
        "Centro Storico",
        "San Donato",
        "Navile",
        "Porto-Saragozza",
        "Reno",
        "Savena",
        "Mazzini",
        "Borgo Panigale",
    ],
    "Modena": [
        "Centro",
        "San Faustino",
        "Buon Pastore",
        "Crocetta",
        "Sacca",
        "Quattro Ville",
    ],
    "Reggio Emilia": [
        "Centro Storico",
        "Roncina",
        "Ospizio",
        "Canalina",
        "Massenzatico",
    ],
    "Piacenza": [
        "Centro",
        "Farnesiana",
        "Sant'Antonino",
        "Besurica",
    ],
    "Ferrara": [
        "Centro Storico",
        "Giardino",
        "Barco",
        "Doro",
    ],
    "Ravenna": [
        "Centro Storico",
        "Darsena",
        "Rione Classense",
        "Marina di Ravenna",
    ],
}

# ── Base monthly rent (€) for a 50m² unfurnished apartment ───────────────────
CITY_BASE_RENT = {
    "Parma":         550,
    "Bologna":       710,
    "Modena":        530,
    "Reggio Emilia": 460,
    "Piacenza":      430,
    "Ferrara":       400,
    "Ravenna":       420,
}

# ── Neighborhood multipliers (relative to city base) — Parma focus ───────────
NEIGHBORHOOD_MULTIPLIER = {
    # Parma
    "Centro Storico":        1.28,
    "Oltretorrente":         1.12,
    "San Leonardo":          0.96,
    "Pablo":                 0.90,
    "Barriera Bixio":        0.84,
    "Montanara":             0.95,
    "Vigatto":               1.00,
    "Golese":                0.87,
    "Università / Campus":   1.18,
    "Cittadella":            1.06,
    "San Pancrazio":         0.93,
    "Cortile San Martino":   0.88,
    # Bologna
    "Porto-Saragozza":       1.20,
    "Navile":                0.92,
    "San Donato":            0.95,
    "Reno":                  0.98,
    "Savena":                0.90,
    "Mazzini":               1.05,
    "Borgo Panigale":        0.85,
    # Generic fallback
    "Centro":                1.20,
}

# ── Energy class rent impact ──────────────────────────────────────────────────
ENERGY_CLASS_IMPACT = {
    "A4 / A3": +0.08,
    "A2 / A1": +0.05,
    "B":        +0.03,
    "C":         0.00,
    "D":        -0.04,
    "E":        -0.08,
    "F":        -0.12,
    "G":        -0.15,
}

# ── Heating type labels ───────────────────────────────────────────────────────
HEATING_TYPES = [
    "Autonomous (gas)",
    "Centralised",
    "Heat pump",
    "District heating",
    "Electric",
]

# ── City stats shown in the comparison chart ──────────────────────────────────
CITY_STATS = {
    "city": CITIES,
    "avg_price_per_sqm": [11.2, 14.8, 10.8, 9.4, 8.8, 8.2, 8.6],   # €/m²/month
    "avg_total_rent":    [560,  740,  540, 460, 430, 410, 430],      # € for ~50m²
}

# ── Amenity labels for display ────────────────────────────────────────────────
AMENITY_LABELS = {
    "furnished":        ("Furnished",       "+15%"),
    "balcony":          ("Balcony/Terrace", "+5%"),
    "parking":          ("Parking",         "+8%"),
    "elevator":         ("Elevator",        "+5%"),
    "near_university":  ("Near University", "+10%"),
    "air_conditioning": ("Air Conditioning","+4%"),
}
