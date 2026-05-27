# scraper/parser.py
# FairRent — Immobiliare.it HTML Parser
# Extracts structured fields from listing cards and detail pages
# Author: Simran Vishnoi | GitHub: Simran-2400

import re
from bs4 import BeautifulSoup


# ── Helpers ────────────────────────────────────────────────────────────────────

def _clean_int(S_text: str) -> int | None:
    """Extract first integer from a string. Returns None if not found."""
    V_match = re.search(r'\d[\d\.,]*', str(S_text).replace('.', '').replace(',', ''))
    return int(V_match.group().replace('.','').replace(',','')) if V_match else None


def _clean_float(S_text: str) -> float | None:
    """Extract first float from a string."""
    V_match = re.search(r'\d+[\.,]?\d*', str(S_text).replace('.', '').replace(',', '.'))
    return float(V_match.group()) if V_match else None


def _has_keyword(S_text: str, *V_keywords) -> bool:
    """Case-insensitive keyword check."""
    S_lower = S_text.lower()
    return any(kw in S_lower for kw in V_keywords)


# ── Listing card parser (search results page) ──────────────────────────────────

def parse_listing_card(S_card_html: BeautifulSoup, S_city: str) -> dict | None:
    """
    Parse a single listing card from the Immobiliare.it search results page.
    Returns a dict of extracted fields, or None if essential fields are missing.
    """
    V_listing = {
        "city":          S_city,
        "neighbourhood": None,
        "price_eur":     None,
        "size_sqm":      None,
        "rooms":         None,
        "bathrooms":     None,
        "floor":         None,
        "furnished":     None,
        "balcony":       False,
        "parking":       False,
        "elevator":      False,
        "energy_class":  None,
        "listing_url":   None,
        "source":        "immobiliare.it",
    }

    try:
        # ── Price ──────────────────────────────────────────────────────────────
        V_price_tag = (
            S_card_html.find("div", {"data-cy": "price"}) or
            S_card_html.find(class_=re.compile(r'price|prezzo', re.I)) or
            S_card_html.find("span", string=re.compile(r'€'))
        )
        if V_price_tag:
            V_listing["price_eur"] = _clean_int(V_price_tag.get_text())

        # ── Location / neighbourhood ───────────────────────────────────────────
        V_loc_tag = (
            S_card_html.find("span", {"data-cy": "location"}) or
            S_card_html.find(class_=re.compile(r'location|localit|zona|indirizzo', re.I))
        )
        if V_loc_tag:
            V_raw_loc = V_loc_tag.get_text(separator=" ", strip=True)
            # Strip city name, keep neighbourhood
            V_listing["neighbourhood"] = V_raw_loc.replace(S_city, "").strip(" ,·-")

        # ── Size ──────────────────────────────────────────────────────────────
        V_size_tag = S_card_html.find(string=re.compile(r'\d+\s*m²', re.I))
        if V_size_tag:
            V_listing["size_sqm"] = _clean_int(V_size_tag)

        # ── Rooms ─────────────────────────────────────────────────────────────
        V_rooms_tag = S_card_html.find(string=re.compile(r'local|vano|room|camera', re.I))
        if V_rooms_tag:
            V_listing["rooms"] = _clean_int(V_rooms_tag)

        # ── Features list ─────────────────────────────────────────────────────
        V_features_text = S_card_html.get_text(" ", strip=True).lower()
        V_listing["furnished"]  = _has_keyword(V_features_text, "arredato", "furnished", "arred")
        V_listing["balcony"]    = _has_keyword(V_features_text, "balcone", "terrazzo", "balcony", "terrace")
        V_listing["parking"]    = _has_keyword(V_features_text, "posto auto", "garage", "parking", "box")
        V_listing["elevator"]   = _has_keyword(V_features_text, "ascensore", "elevator", "lift")

        # ── Energy class ──────────────────────────────────────────────────────
        V_energy_match = re.search(r'classe\s*([A-G][1-4]?)|energy\s*class\s*([A-G][1-4]?)',
                                    V_features_text, re.I)
        if V_energy_match:
            V_listing["energy_class"] = (V_energy_match.group(1) or V_energy_match.group(2)).upper()

        # ── Listing URL ───────────────────────────────────────────────────────
        V_link = S_card_html.find("a", href=re.compile(r'/annunci/'))
        if V_link:
            V_href = V_link.get("href", "")
            V_listing["listing_url"] = (
                "https://www.immobiliare.it" + V_href
                if V_href.startswith("/") else V_href
            )

        # ── Require at least price OR size to be valid ────────────────────────
        if V_listing["price_eur"] is None and V_listing["size_sqm"] is None:
            return None

        return V_listing

    except Exception:
        return None


# ── Full page parser ───────────────────────────────────────────────────────────

def parse_search_page(S_html: str, S_city: str) -> list[dict]:
    """
    Parse an entire Immobiliare.it search results page.
    Returns list of listing dicts.
    """
    V_soup = BeautifulSoup(S_html, "html.parser")

    # Immobiliare.it listing cards — try multiple selector patterns
    V_cards = (
        V_soup.find_all("li", {"data-cy": re.compile(r'result-card|listing')}) or
        V_soup.find_all("div", {"data-cy": re.compile(r'result-card|listing')}) or
        V_soup.find_all(class_=re.compile(r'nd-list__item|listing-item|result-item', re.I)) or
        V_soup.find_all("article")
    )

    V_results = []
    for V_card in V_cards:
        V_parsed = parse_listing_card(V_card, S_city)
        if V_parsed:
            V_results.append(V_parsed)

    return V_results


# ── Next page URL extractor ────────────────────────────────────────────────────

def get_next_page_url(S_html: str) -> str | None:
    """Extract the 'next page' URL from a search results page."""
    V_soup = BeautifulSoup(S_html, "html.parser")
    V_next = (
        V_soup.find("a", {"data-cy": "next-page"}) or
        V_soup.find("a", {"aria-label": re.compile(r'next|successiv', re.I)}) or
        V_soup.find("a", rel="next")
    )
    if V_next:
        V_href = V_next.get("href", "")
        return "https://www.immobiliare.it" + V_href if V_href.startswith("/") else V_href
    return None
