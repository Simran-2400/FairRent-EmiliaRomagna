# app.py — FairRent Emilia-Romagna
# Author: Simran Vishnoi | GitHub: Simran-2400

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.reference_data import (
    CITIES, NEIGHBORHOODS, CITY_STATS,
    ENERGY_CLASS_IMPACT, HEATING_TYPES,
    CITY_BASE_RENT, NEIGHBORHOOD_MULTIPLIER,
)
from model.predictor import predict_fair_rent, get_verdict, model_is_trained

st.set_page_config(
    page_title="FairRent · Emilia-Romagna",
    page_icon="🏠", layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=DM+Sans:wght@300;400;500;600&display=swap');

:root {
    --blue-dark:  #002D72; --blue-mid: #003F8A; --blue-light: #1565C0;
    --gold: #F2C94C;       --gold-bg:  #FFF8E1;
    --bg:   #EEF1F7;       --card:     #FFFFFF;
    --text: #1A1A2E;       --muted:    #6B7280;  --border: #DDE3EE;
}

/* Base */
.stApp { background: var(--bg) !important; }
.stApp * { font-family: 'DM Sans', sans-serif !important; }
.block-container { padding-top: 1rem !important; max-width: 1180px; }

/* Kill ALL heading watermarks — Streamlit renders them huge */
h1,h2,h3,h4 { font-size: 14px !important; font-weight: 600 !important;
               color: var(--text) !important; margin: 0 !important; }

/* Sidebar */
[data-testid="stSidebar"] { background: var(--card) !important; border-right:1px solid var(--border); }
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* ── Sidebar inputs — force white bg + dark text ── */
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-baseweb="base-input"],
[data-testid="stSidebar"] [data-baseweb="base-input"] input,
[data-testid="stSidebar"] div[data-testid="stNumberInputContainer"],
[data-testid="stSidebar"] div[data-testid="stNumberInputContainer"] input {
    background-color: #FFFFFF !important;
    color: #1A1A2E !important;
    border-color: #DDE3EE !important;
}

/* Dropdown menu options */
[data-baseweb="popover"] ul li,
[data-baseweb="menu"] ul li,
[role="option"] {
    background-color: #FFFFFF !important;
    color: #1A1A2E !important;
}
[role="option"]:hover {
    background-color: #EEF1F7 !important;
}

/* Selected option text in dropdowns */
[data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-baseweb="select"] div {
    color: #1A1A2E !important;
}

/* Number input +/- buttons */
[data-testid="stSidebar"] button[data-testid="stNumberInputStepUp"],
[data-testid="stSidebar"] button[data-testid="stNumberInputStepDown"] {
    background-color: #F0F2F6 !important;
    color: #1A1A2E !important;
    border-color: #DDE3EE !important;
}

/* st.container(border=True) — style as our card */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 14px !important;
    box-shadow: 0 1px 10px rgba(0,0,0,0.06) !important;
    padding: 6px 4px !important;
}

/* Remove inner padding artifact */
[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {
    padding: 10px 14px !important;
    gap: 6px !important;
}

/* Plotly chart transparent */
.stPlotlyChart, [data-testid="stPlotlyChart"] > div { background: transparent !important; }

/* Hero card */
.hero {
    background: linear-gradient(140deg, #002D72 0%, #1565C0 100%);
    border-radius: 16px; padding: 30px 26px; text-align: center;
    color: white; box-shadow: 0 6px 24px rgba(0,45,114,0.28);
}
.hero-lbl { font-size:10px !important; letter-spacing:3px; text-transform:uppercase; opacity:.65; margin-bottom:6px; }
.hero-amt { font-family:'Playfair Display',serif !important; font-size:56px !important;
            font-weight:700 !important; color:#F2C94C !important; line-height:1.1; }
.hero-loc { font-size:13px; opacity:.7; margin-top:6px; }
.hero-rng { display:inline-block; background:rgba(255,255,255,.13); border-radius:7px;
            padding:4px 14px; font-size:12px; margin-top:10px; }

/* Stat pills */
.pill { display:inline-block; background:var(--gold-bg); color:var(--blue-dark);
        border-radius:20px; padding:3px 12px; font-size:12px; font-weight:600; margin:2px; }

/* Amenity tags */
.am-on  { display:inline-block; background:#EBF5FB; color:#1565C0; border:1px solid #AED6F1;
           border-radius:7px; padding:3px 10px; font-size:12px; font-weight:500; margin:2px 2px 4px 0; }
.am-off { display:inline-block; background:#F5F5F5; color:#BDBDBD; border:1px solid #E0E0E0;
           border-radius:7px; padding:3px 10px; font-size:12px; margin:2px 2px 4px 0;
           text-decoration:line-through; }

/* Misc */
.sec-tag   { font-size:10px !important; font-weight:600 !important; letter-spacing:2.5px;
             text-transform:uppercase; color:var(--muted) !important; display:block; margin-bottom:4px; }
.ph-badge  { display:inline-block; background:#F2C94C; color:#002D72; border-radius:5px;
             padding:2px 9px; font-size:10px; font-weight:700; letter-spacing:1px; }
.fr-hr     { height:1px; background:var(--border); margin:14px 0; }
.card-ttl  { font-size:15px !important; font-weight:700 !important; color:var(--text) !important; margin-bottom:1px !important; }
.card-sub  { font-size:12px !important; color:var(--muted) !important; margin-bottom:6px !important; }

/* Verdict card */
.vcard { border-radius:12px; padding:16px 18px; margin-bottom:12px; }

/* Button */
.stButton button { background:#003F8A !important; color:white !important; border:none !important;
    border-radius:9px !important; font-weight:600 !important; font-size:13px !important; width:100%; }
.stButton button:hover { background:#002D72 !important; }
</style>
""", unsafe_allow_html=True)

# ── SIDEBAR ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div style="text-align:center;padding:12px 0 10px;border-bottom:1px solid #DDE3EE;margin-bottom:12px;">'
        '<span style="font-family:Playfair Display,serif;font-size:19px;font-weight:700;color:#002D72;">🏠 FairRent</span><br>'
        '<span style="font-size:10px;color:#6B7280;letter-spacing:1.5px;text-transform:uppercase;">Emilia-Romagna · Italy</span>'
        '</div>', unsafe_allow_html=True)

    st.markdown('<span class="sec-tag">📍 Location</span>', unsafe_allow_html=True)
    S_city          = st.selectbox("City", CITIES, index=0)
    S_neighbourhood = st.selectbox("Neighbourhood", NEIGHBORHOODS[S_city])
    st.markdown('<div class="fr-hr"></div>', unsafe_allow_html=True)

    st.markdown('<span class="sec-tag">📐 Apartment Details</span>', unsafe_allow_html=True)
    S_size_sqm = st.slider("Size (m²)", 15, 200, 55, 5)
    S_rooms    = st.selectbox("Number of Rooms", [1,2,3,4,5,6], index=1)
    S_floor    = st.number_input("Floor", 0, 20, 2, help="Ground floor = 0")
    st.markdown('<div class="fr-hr"></div>', unsafe_allow_html=True)

    st.markdown('<span class="sec-tag">✨ Amenities</span>', unsafe_allow_html=True)
    Sc1, Sc2 = st.columns(2)
    with Sc1:
        S_furnished  = st.toggle("Furnished", value=True)
        S_balcony    = st.toggle("Balcony",   value=False)
        S_parking    = st.toggle("Parking",   value=False)
    with Sc2:
        S_elevator   = st.toggle("Elevator",  value=True)
        S_near_uni   = st.toggle("Near Uni",  value=True)
        S_ac         = st.toggle("AC",        value=False)
    st.markdown('<div class="fr-hr"></div>', unsafe_allow_html=True)

    st.markdown('<span class="sec-tag">⚡ Technical</span>', unsafe_allow_html=True)
    S_energy  = st.selectbox("Energy Class", list(ENERGY_CLASS_IMPACT.keys()), index=2)
    S_heating = st.selectbox("Heating", HEATING_TYPES)
    st.markdown('<div class="fr-hr"></div>', unsafe_allow_html=True)

    st.markdown('<span class="sec-tag">💶 Check a Quoted Price</span>', unsafe_allow_html=True)
    S_check = st.toggle("Compare with landlord quote", value=False)
    S_quote = 0
    if S_check:
        S_quote = st.number_input("Landlord asking (€/mo)", 100, 5000, 600, 10)
    st.markdown("<br>", unsafe_allow_html=True)
    st.button("🔍  Analyse Rent", use_container_width=True)

# ── PREDICTION ─────────────────────────────────────────────────────────────────
R = predict_fair_rent(
    S_city=S_city, S_neighborhood=S_neighbourhood,
    S_size_sqm=S_size_sqm, S_rooms=S_rooms, S_floor=S_floor,
    S_furnished=S_furnished, S_balcony=S_balcony, S_parking=S_parking,
    S_elevator=S_elevator, S_near_university=S_near_uni,
    S_air_conditioning=S_ac, S_energy_class=S_energy, S_heating=S_heating,
)
V_pred  = R["predicted_rent"]
V_psqm  = R["price_per_sqm"]
V_lo    = R["range_low"]
V_hi    = R["range_high"]
V_break = R["amenity_breakdown"]

# ── PAGE HEADER ─────────────────────────────────────────────────────────────────
C_h1, C_h2 = st.columns([7,1])
with C_h1:
    st.markdown(
        '<div style="font-family:Playfair Display,serif;font-size:24px;font-weight:700;'
        'color:#1A1A2E;line-height:1.2;margin-bottom:2px;">🏠 FairRent · Emilia-Romagna</div>'
        '<div style="font-size:13px;color:#6B7280;">Know the fair price before you sign. '
        'Prime focus: <strong style="color:#1A1A2E;">Parma</strong>.</div>',
        unsafe_allow_html=True)
with C_h2:
    st.markdown('<div style="text-align:right;padding-top:8px;">'
                '<span class="ph-badge">PHASE 3 — ML</span></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── ROW 1 : Hero + Info/Verdict ────────────────────────────────────────────────
C1, C2 = st.columns([1,1], gap="medium")

with C1:
    with st.container(border=True):
        st.markdown(f"""
        <div class="hero">
            <div class="hero-lbl">Fair Monthly Rent</div>
            <div class="hero-amt">€{V_pred:,}</div>
            <div class="hero-loc">{S_size_sqm} m² · {S_neighbourhood}, {S_city}</div>
            <div class="hero-rng">Market range &nbsp;€{V_lo:,} – €{V_hi:,}</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(
            f'<div style="text-align:center;margin-top:10px;">'
            f'<span class="pill">€{V_psqm:.2f}/m²</span>'
            f'<span class="pill">{S_rooms} room{"s" if S_rooms>1 else ""}</span>'
            f'<span class="pill">Floor {S_floor}</span>'
            f'<span class="pill">Energy {S_energy}</span></div>',
            unsafe_allow_html=True)

with C2:
    with st.container(border=True):
        if S_check and S_quote > 0:
            V = get_verdict(V_pred, S_quote)
            st.markdown(f"""
            <div class="vcard" style="background:{V['bg']};border-left:5px solid {V['border']};">
                <div style="font-size:17px;font-weight:700;color:{V['colour']};margin-bottom:3px;">{V['label']}</div>
                <div style="font-size:13px;color:#6B7280;">{V['detail']}</div>
                <br>
                <table style="width:100%;font-size:13px;color:#374151;">
                    <tr><td>Landlord asking</td>
                        <td style="text-align:right;font-weight:600;">€{S_quote:,}/mo</td></tr>
                    <tr><td>Fair market price</td>
                        <td style="text-align:right;font-weight:600;color:{V['colour']};">€{V_pred:,}/mo</td></tr>
                    <tr style="border-top:1px solid #E5E9F0;"><td>Difference</td>
                        <td style="text-align:right;font-weight:700;color:{V['colour']};">
                        {'+' if V['diff_pct']>0 else ''}€{S_quote-V_pred:,}
                        ({'+' if V['diff_pct']>0 else ''}{V['diff_pct']:.1f}%)</td></tr>
                </table>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(
                '<div style="font-size:14px;font-weight:700;color:#1A1A2E;margin-bottom:8px;">How to use</div>'
                '<div style="font-size:13px;color:#6B7280;line-height:1.9;">'
                '1. Fill in apartment details in the sidebar.<br>'
                '2. Fair rent updates instantly.<br>'
                '3. Toggle <em>Compare with landlord quote</em> to check if you\'re being overcharged.'
                '</div>'
                '<div style="font-size:11px;color:#9CA3AF;margin-top:10px;">'
                '⚠️ Powered by XGBoost (R² = 0.797, MAE = €81.5). Trained on 1,270 Emilia-Romagna listings.'
                '</div>', unsafe_allow_html=True)

        st.markdown('<div class="fr-hr"></div>', unsafe_allow_html=True)
        st.markdown('<span class="sec-tag">Amenities in this apartment</span>', unsafe_allow_html=True)
        V_am = {"Furnished":(S_furnished,"+15%"),"Balcony":(S_balcony,"+5%"),
                "Parking":(S_parking,"+8%"),"Elevator":(S_elevator,"+5%"),
                "Near Uni":(S_near_uni,"+10%"),"AC":(S_ac,"+4%")}
        st.markdown("".join(
            f'<span class="am-on">✓ {lb} <b>{pc}</b></span>' if on
            else f'<span class="am-off">{lb}</span>'
            for lb,(on,pc) in V_am.items()
        ), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── ROW 2 : Price Drivers | City Comparison ────────────────────────────────────
C3, C4 = st.columns([1,1], gap="medium")

with C3:
    with st.container(border=True):
        st.markdown(
            '<div class="card-ttl">Price Drivers</div>'
            '<div class="card-sub">What is pushing rent up or down</div>',
            unsafe_allow_html=True)
        if V_break:
            V_dl = list(V_break.keys())
            V_dv = [round(v*100,1) for v in V_break.values()]
            fig1 = go.Figure(go.Bar(
                x=V_dv, y=V_dl, orientation="h",
                marker_color=["#E74C3C" if v>0 else "#27AE60" for v in V_dv],
                text=[f"{'+' if v>0 else ''}{v:.1f}%" for v in V_dv],
                textposition="outside", textfont=dict(size=11),
            ))
            fig1.update_layout(
                height=260, margin=dict(l=150,r=85,t=4,b=4),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(showgrid=False,showticklabels=False,zeroline=True,zerolinecolor="#DDE3EE"),
                yaxis=dict(tickfont=dict(size=12,color="#374151"), automargin=True),
                showlegend=False,
            )
            st.plotly_chart(fig1, use_container_width=True)
        else:
            st.markdown('<p style="color:#9CA3AF;font-size:13px;padding:16px 0;">No adjustments active.</p>',
                        unsafe_allow_html=True)

with C4:
    with st.container(border=True):
        st.markdown(
            '<div class="card-ttl">City Comparison</div>'
            '<div class="card-sub">Average €/m² across Emilia-Romagna</div>',
            unsafe_allow_html=True)
        V_cdf = pd.DataFrame({"City":CITY_STATS["city"],"v":CITY_STATS["avg_price_per_sqm"]})
        fig2 = go.Figure(go.Bar(
            x=V_cdf["City"], y=V_cdf["v"],
            marker_color=["#003F8A" if c==S_city else "#AED6F1" for c in V_cdf["City"]],
            text=[f"€{v}" for v in V_cdf["v"]],
            textposition="outside", textfont=dict(size=11),
        ))
        fig2.update_layout(
            height=240, margin=dict(l=0,r=0,t=4,b=4),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(showgrid=True,gridcolor="#EEF0F5",title="€/m²/month",tickfont=dict(size=11)),
            xaxis=dict(tickfont=dict(size=11)),
            showlegend=False,
        )
        st.plotly_chart(fig2, use_container_width=True)
        st.markdown(
            f'<div style="text-align:center;margin-top:-6px;">'
            f'<span class="pill">Selected: {S_city} · €{V_psqm:.2f}/m²</span></div>',
            unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── ROW 3 : Parma Neighbourhood Heatmap ────────────────────────────────────────
with st.container(border=True):
    st.markdown(
        '<div class="card-ttl">Parma — Neighbourhood Price Index</div>'
        '<div class="card-sub">Relative rent multiplier per neighbourhood (1.00 = city average)</div>',
        unsafe_allow_html=True)
    V_hoods  = NEIGHBORHOODS["Parma"]
    V_mults  = [NEIGHBORHOOD_MULTIPLIER.get(n,1.0) for n in V_hoods]
    V_prices = [round(CITY_BASE_RENT["Parma"]*m) for m in V_mults]
    V_hdf    = pd.DataFrame({"N":V_hoods,"M":V_mults,"P":V_prices}).sort_values("M",ascending=True)
    V_hcols  = [
        "#F2C94C" if n==S_neighbourhood else
        "#002D72" if m>=1.20 else "#003F8A" if m>=1.10 else
        "#1565C0" if m>=1.00 else "#64B5F6"  if m>=0.90 else "#AED6F1"
        for n,m in zip(V_hdf["N"],V_hdf["M"])
    ]
    fig3 = go.Figure(go.Bar(
        y=V_hdf["N"], x=V_hdf["M"], orientation="h",
        marker_color=V_hcols,
        text=[f"×{m:.2f}  ≈ €{p}/mo" for m,p in zip(V_hdf["M"],V_hdf["P"])],
        textposition="outside", textfont=dict(size=11),
    ))
    fig3.update_layout(
        height=400, margin=dict(l=0,r=185,t=4,b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(range=[0.7,1.55],showgrid=True,gridcolor="#EEF0F5",
                   title="Price multiplier vs city average",tickfont=dict(size=11)),
        yaxis=dict(tickfont=dict(size=12,color="#374151")),
        showlegend=False,
    )
    st.plotly_chart(fig3, use_container_width=True)
    st.markdown(
        '<div style="font-size:12px;color:#6B7280;">'
        '<span style="background:#F2C94C;padding:2px 8px;border-radius:4px;color:#002D72;font-weight:700;">■</span> Your selection &nbsp;'
        '<span style="background:#002D72;padding:2px 8px;border-radius:4px;color:white;font-weight:700;">■</span> Premium &nbsp;'
        '<span style="background:#64B5F6;padding:2px 8px;border-radius:4px;color:white;font-weight:700;">■</span> Budget-friendly'
        '</div>', unsafe_allow_html=True)

# ── FOOTER ──────────────────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(
    '<div style="text-align:center;font-size:11px;color:#9CA3AF;padding-bottom:16px;">'
    'FairRent · Emilia-Romagna &nbsp;|&nbsp; Built by <strong>Simran Vishnoi</strong> '
    '· University of Parma &nbsp;|&nbsp; Phase 3: XGBoost ML model · R² 0.797 · MAE €81'
    '</div>', unsafe_allow_html=True)
