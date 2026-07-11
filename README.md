# FairRent — Emilia-Romagna

Predicts a fair market rent for apartments in Emilia-Romagna (focus on Parma) so students and newcomers can tell whether a listing is overpriced before signing. Streamlit app with an XGBoost model behind it.

I started this while apartment hunting in Parma myself. Listings vary wildly for similar flats and it's hard to know what's normal if you're new to Italy.

## What it does

- Enter size, zone, floor, energy class and amenities, get a predicted fair rent
- Compare a landlord's asking price against the prediction
- Neighbourhood comparison for Parma and price-per-m2 across Emilia-Romagna cities
- Shows which features push the predicted price up or down

## Data

Training data is currently synthetic, generated in `scraper/generate_synthetic_data.py` using published market parameters from Agenzia delle Entrate OMI data and Idealista/Immobiliare market reports (2023-2024). A Playwright scraper for real Immobiliare.it listings is in `scraper/` and is the next step, so treat current predictions as indicative, not exact.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Author

Simran Vishnoi — MSc Data Science for Management, University of Parma
