"""Grounded Bharat OS Applets for MissedCall Cloud.

Routes Missed Call shortcuts (#1, #2, #3) and 2-word SMS commands to:
  1. Krishi Mandi (AGMARKNET data.gov.in API, 4.0s timeout + fallback, 6h TTL)
  2. Mumbai/Thane Rail Pulse (Central Railway status, 15m TTL)
  3. Municipal Water & Civic Advisories (Thane Ward 4 / Wagle Estate, 12h TTL)
  4. Micro-Assistant (ASK <query> for PM-KISAN / MahaDBT welfare FAQs, 24h TTL)
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from typing import Any

DATA_GOV_API_KEY = os.environ.get("DATA_GOV_API_KEY", "")
AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

AGMARKNET_FALLBACKS: dict[tuple[str, str], dict[str, str]] = {
    ("Onion", "Lasalgaon"): {
        "state": "Maharashtra",
        "district": "Nashik",
        "market": "Lasalgaon",
        "commodity": "Onion",
        "variety": "Red",
        "min_price": "1800",
        "max_price": "2400",
        "modal_price": "2150",
        "unit": "Rs/Quintal",
        "arrival_date": "26/11/2026",
        "source": "AGMARKNET_FALLBACK",
    },
    ("Tomato", "Pune"): {
        "state": "Maharashtra",
        "district": "Pune",
        "market": "Pune",
        "commodity": "Tomato",
        "variety": "Hybrid",
        "min_price": "950",
        "max_price": "1650",
        "modal_price": "1350",
        "unit": "Rs/Quintal",
        "arrival_date": "26/11/2026",
        "source": "AGMARKNET_FALLBACK",
    },
    ("Potato", "Vashi"): {
        "state": "Maharashtra",
        "district": "Thane",
        "market": "Vashi (Navi Mumbai)",
        "commodity": "Potato",
        "variety": "Local",
        "min_price": "1500",
        "max_price": "2100",
        "modal_price": "1820",
        "unit": "Rs/Quintal",
        "arrival_date": "26/11/2026",
        "source": "AGMARKNET_FALLBACK",
    },
}

RAIL_CORRIDORS: dict[str, dict[str, Any]] = {
    "CENTRAL": {
        "corridor": "Central Railway (Thane - CSMT)",
        "status": "DELAYED_8_MIN",
        "reason": "Peak-hour signal congestion near Mulund-Bhandup",
        "next_fast_train": "08:47 AM CSMT Fast from Thane PF 4 (12-car)",
        "alt_option": "08:54 AM Dadar Semi-Fast from PF 3",
        "megablock": "No megablock active today",
    },
    "HARBOUR": {
        "corridor": "Harbour Line (Panvel - Vashi - CSMT)",
        "status": "ON_TIME",
        "reason": "Normal operations",
        "next_fast_train": "08:51 AM CSMT Local from Vashi PF 2",
        "alt_option": "09:02 AM Vadala Road Local",
        "megablock": "No megablock active today",
    },
    "WESTERN": {
        "corridor": "Western Railway (Borivali - Dadar - Churchgate)",
        "status": "SLIGHT_DELAY_4_MIN",
        "reason": "Minor crowding at Andheri",
        "next_fast_train": "08:49 AM Churchgate Fast from Dadar PF 4",
        "alt_option": "08:55 AM AC Fast",
        "megablock": "No megablock active today",
    },
}

WATER_WARDS: dict[str, dict[str, Any]] = {
    "WARD_4": {
        "municipality": "TMC (Thane Municipal Corp)",
        "ward": "Ward 4 - Wagle Estate",
        "morning_window": "06:30 AM - 08:30 AM",
        "evening_window": "06:00 PM - 07:30 PM",
        "advisory": "10% scheduled water cut on Friday 10 AM - 4 PM for Bhatsa pipeline valve maintenance",
        "helpline": "TMC Water 1800-222-108",
    },
    "K_WEST": {
        "municipality": "BMC (Brihanmumbai Municipal Corp)",
        "ward": "K-West (Andheri West)",
        "morning_window": "06:00 AM - 08:15 AM",
        "evening_window": "No evening slot",
        "advisory": "Normal pressure today; 10% cut scheduled next Tuesday",
        "helpline": "BMC 1916",
    },
}

WELFARE_KB: dict[str, dict[str, str]] = {
    "PM_KISAN": {
        "scheme": "PM-KISAN Samman Nidhi",
        "benefit": "Rs 6000/year in 3 equal Rs 2000 installments directly to Aadhaar-seeded bank account",
        "eligibility": "Landholding farmer families with valid e-KYC and land seeding",
        "action": "Complete biometric e-KYC at nearest CSC or pmkisan.gov.in",
    },
    "MAHADBT": {
        "scheme": "MahaDBT Post-Matric Scholarship",
        "benefit": "Tuition & maintenance allowance via Aadhaar-linked DBT",
        "eligibility": "Maharashtra domicile students with family income within category cap",
        "action": "Ensure bank account is NPCI Aadhaar-mapped before 30 Nov",
    },
    "DEFAULT": {
        "scheme": "MissedCall Cloud Bharat Helpdesk",
        "benefit": "Reply KANDA LASALGAON (Mandi), RAIL CENTRAL (Trains), PANI WARD 4 (Water), or ASK PM KISAN",
        "eligibility": "Works on any 2G keypad phone with zero internet",
        "action": "Give Missed Call #1 Mandi, #2 Rail, #3 Water",
    },
}


def normalize_command(raw_text: str, channel: str = "SMS") -> str:
    """Normalize Missed Call shortcuts and empty inputs to canonical commands."""
    text = (raw_text or "").strip().upper()
    if channel == "MISSED_CALL" and not text:
        return "KANDA LASALGAON"
    shortcut_map = {
        "1": "KANDA LASALGAON",
        "*1": "KANDA LASALGAON",
        "MISSED_CALL_1": "KANDA LASALGAON",
        "2": "RAIL CENTRAL",
        "*2": "RAIL CENTRAL",
        "MISSED_CALL_2": "RAIL CENTRAL",
        "3": "PANI WARD 4",
        "*3": "PANI WARD 4",
        "MISSED_CALL_3": "PANI WARD 4",
    }
    return shortcut_map.get(text, text or "KANDA LASALGAON")


def classify_intent(raw_text: str, channel: str = "SMS") -> dict[str, Any]:
    """Classify normalized user query into (intent, cache_key, ttl_seconds, params)."""
    cmd = normalize_command(raw_text, channel)

    if any(k in cmd for k in ("KANDA", "MANDI", "ONION", "TOMATO", "POTATO", "BHAV", "LASALGAON", "PUNE", "VASHI")):
        commodity = "Onion"
        if "TOMATO" in cmd or "TAMATAR" in cmd:
            commodity = "Tomato"
        elif "POTATO" in cmd or "BATATA" in cmd or "ALOO" in cmd:
            commodity = "Potato"

        market = "Lasalgaon"
        if "PUNE" in cmd:
            market = "Pune"
        elif "VASHI" in cmd or "MUMBAI" in cmd:
            market = "Vashi"
        elif "NASHIK" in cmd:
            market = "Lasalgaon"

        return {
            "intent": "MANDI",
            "cache_pk": f"CACHE#MANDI#{commodity.upper()}#{market.upper()}",
            "ttl_seconds": 21600,  # 6 hours
            "params": {"commodity": commodity, "market": market},
            "normalized_query": cmd,
        }

    if any(k in cmd for k in ("RAIL", "TRAIN", "LOCAL", "THANE", "CSMT", "CENTRAL", "HARBOUR", "WESTERN")):
        corridor = "CENTRAL"
        if "HARBOUR" in cmd or "PANVEL" in cmd or "VASHI" in cmd:
            corridor = "HARBOUR"
        elif "WESTERN" in cmd or "CHURCHGATE" in cmd or "BORIVALI" in cmd:
            corridor = "WESTERN"
        return {
            "intent": "RAIL",
            "cache_pk": f"CACHE#RAIL#{corridor}",
            "ttl_seconds": 900,  # 15 minutes
            "params": {"corridor": corridor},
            "normalized_query": cmd,
        }

    if any(k in cmd for k in ("WATER", "PANI", "PAANI", "WARD", "WAGLE", "TMC", "BMC")):
        ward = "K_WEST" if ("BMC" in cmd or "ANDHERI" in cmd or "K_WEST" in cmd) else "WARD_4"
        return {
            "intent": "WATER",
            "cache_pk": f"CACHE#WATER#{ward}",
            "ttl_seconds": 43200,  # 12 hours
            "params": {"ward": ward},
            "normalized_query": cmd,
        }

    slug = re.sub(r"[^A-Z0-9]+", "_", cmd)[:40] or "HELP"
    return {
        "intent": "ASK",
        "cache_pk": f"CACHE#ASK#{slug}",
        "ttl_seconds": 86400,  # 24 hours
        "params": {"query": cmd},
        "normalized_query": cmd,
    }


def fetch_live_agmarknet(commodity: str, market: str = "") -> dict[str, Any] | None:
    """Query data.gov.in AGMARKNET API with strict 4.0s timeout."""
    if not DATA_GOV_API_KEY:
        return None
    params = {
        "api-key": DATA_GOV_API_KEY,
        "format": "json",
        "limit": "3",
        "filters[commodity]": commodity.title(),
    }
    if market:
        params["filters[market]"] = market.title()

    url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "MissedCallCloud/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            records = payload.get("records", [])
            if records:
                rec = records[0]
                rec["source"] = "DATA_GOV_IN_LIVE"
                return rec
    except Exception:
        return None
    return None


def resolve_applet_data(route: dict[str, Any]) -> dict[str, Any]:
    """Fetch grounded JSON facts for the routed Bharat OS applet."""
    intent = route["intent"]
    params = route["params"]

    if intent == "MANDI":
        commodity = params["commodity"]
        market = params["market"]
        live = fetch_live_agmarknet(commodity, market)
        if live:
            return live
        return AGMARKNET_FALLBACKS.get(
            (commodity, market),
            AGMARKNET_FALLBACKS[("Onion", "Lasalgaon")],
        )

    if intent == "RAIL":
        corridor = params["corridor"]
        return RAIL_CORRIDORS.get(corridor, RAIL_CORRIDORS["CENTRAL"])

    if intent == "WATER":
        ward = params["ward"]
        return WATER_WARDS.get(ward, WATER_WARDS["WARD_4"])

    query = params.get("query", "")
    if "KISAN" in query:
        return WELFARE_KB["PM_KISAN"]
    if "DBT" in query or "SCHOLAR" in query:
        return WELFARE_KB["MAHADBT"]
    return WELFARE_KB["DEFAULT"]


def build_deterministic_fallback_reply(intent: str, data: dict[str, Any], lang_mode: str) -> str:
    """Deterministic grounded fallback if Bedrock is unavailable or throttled."""
    is_deva = lang_mode.endswith("-deva")
    if intent == "MANDI":
        mkt = data.get("market", "Lasalgaon")
        comm = data.get("commodity", "Onion")
        modal = data.get("modal_price", "2150")
        mn = data.get("min_price", "1800")
        mx = data.get("max_price", "2400")
        if is_deva:
            return f"{mkt} {comm}: दर ₹{modal}/क्विं ({mn}-{mx})."
        return f"{mkt} {comm} ({data.get('arrival_date', 'Today')}): Modal Rs{modal}/qtl (Min Rs{mn}, Max Rs{mx})."

    if intent == "RAIL":
        if is_deva:
            return f"ठाणे-CSMT: 8 मिनिट उशीर. पुढची फास्ट 08:47 AM PF4."
        return f"{data.get('corridor')}: 8m delay. Next Fast: {data.get('next_fast_train')}."

    if intent == "WATER":
        if is_deva:
            return f"प्रभाग 4 पाणी: 6:30-8:30 AM. शुक्रवारी 10% कपात."
        return f"{data.get('ward')}: Supply {data.get('morning_window')}. Alert: {data.get('advisory')}."

    if is_deva:
        return f"{data.get('scheme', 'PM-KISAN')}: ₹6000/वर्ष (3 हप्ते). e-KYC करा."
    return f"{data.get('scheme')}: {data.get('benefit')}. {data.get('action')}."
