# 🏠 FairRent — Emilia-Romagna

> Know the fair price before you sign.

A data-science tool that predicts the **fair market rent** for apartments in Emilia-Romagna, Italy — with prime focus on **Parma**. Input your apartment's details and instantly see what you *should* be paying, whether you're being overcharged, and how your neighbourhood compares.

Built by **Simran Vishnoi** | University of Parma | Data Science for Management

---

## Features

- 🔍 **Fair rent prediction** based on size, location, amenities, energy class
- ⚠️ **Overpriced detector** — compare a landlord's quote vs market price
- 📍 **Parma neighbourhood heatmap** — see which areas are premium vs budget
- 🏙️ **City comparison** — price per m² across all Emilia-Romagna cities
- 💡 **Price driver breakdown** — exactly what's pushing rent up or down

---

## Project Phases

| Phase | Status | Description |
|-------|--------|-------------|
| **1 — UI** | ✅ Done | Streamlit app, formula-based model |
| **2 — Data** | 🔜 Next | Scrape Immobiliare.it listings |
| **3 — ML** | 🔜 Next | Train Random Forest + XGBoost model |
| **4 — Deploy** | 🔜 Next | Streamlit Cloud deployment |

---

## Run Locally

```bash
git clone https://github.com/Simran-2400/FairRent-EmiliaRomagna.git
cd FairRent-EmiliaRomagna
pip install -r requirements.txt
streamlit run app.py
```

---

## Tech Stack

- **Frontend**: Streamlit, Plotly
- **ML (Phase 2)**: scikit-learn, XGBoost
- **Scraping (Phase 2)**: BeautifulSoup, Requests
- **Data**: Immobiliare.it (Emilia-Romagna listings)

---

## Cities Covered

Parma · Bologna · Modena · Reggio Emilia · Piacenza · Ferrara · Ravenna

---

*Data Science for Management · University of Parma*
