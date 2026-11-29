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
from urllib.error import HTTPError, URLError
from datetime import datetime
from decimal import Decimal, InvalidOperation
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

RAIL_CORRIDORS = {
    "CENTRAL": ("Central", "cr.indianrailways.gov.in"),
    "HARBOUR": ("Harbour", "cr.indianrailways.gov.in"),
    "WESTERN": ("Western", "wr.indianrailways.gov.in"),
}
WATER_WARDS = {
    "WARD_4": ("Thane Ward 4", "thanecity.gov.in"),
    "K_WEST": ("Mumbai K-West", "portal.mcgm.gov.in"),
}
WELFARE_KB = {
    "PM_KISAN": "PM-KISAN: Eligible families get Rs6000/year in 3 instalments. For e-KYC visit a CSC or pmkisan.gov.in.",
    "MAHADBT": "MahaDBT: Post-matric scholarships vary by scheme. For eligibility and applications: mahadbt.maharashtra.gov.in.",
    "DEFAULT": "Try ASK PM KISAN or ASK MAHADBT for official scheme information.",
}
WELFARE_FOLLOWUPS = {
    "PM_KISAN": {
        "HOW MUCH": "PM-KISAN: Eligible families receive Rs6000/year in 3 instalments of Rs2000. Source: pmkisan.gov.in.",
        "HOW DO I APPLY": "PM-KISAN: Use New Farmer Registration at pmkisan.gov.in or ask a Common Service Centre (CSC) for help.",
        "HOW DO I DO EKYC": "PM-KISAN e-KYC: Use OTP on pmkisan.gov.in or visit a Common Service Centre for biometric e-KYC.",
    },
    "MAHADBT": {
        "HOW MUCH": "MahaDBT: Scholarship amounts vary by scheme. Check your scheme's benefits at mahadbt.maharashtra.gov.in.",
        "HOW DO I APPLY": "MahaDBT: Register at mahadbt.maharashtra.gov.in, complete your profile and choose an eligible scholarship.",
    },
}
FOLLOWUP_ALIASES = {
    "HOW MUCH": "HOW MUCH",
    "HOW DO I APPLY": "HOW DO I APPLY",
    "HOW TO APPLY": "HOW DO I APPLY",
    "HOW DO I DO EKYC": "HOW DO I DO EKYC",
    "HOW TO DO EKYC": "HOW DO I DO EKYC",
    "SOURCE": "SOURCE",
    "WHEN": "WHEN",
    "WHEN WAS IT UPDATED": "WHEN",
    "WHAT ABOUT PUNE": "WHAT ABOUT PUNE",
    "WHAT ABOUT VASHI": "WHAT ABOUT VASHI",
    "WHAT ABOUT LASALGAON": "WHAT ABOUT LASALGAON",
    "WHAT ABOUT HARBOUR": "WHAT ABOUT HARBOUR",
    "WHAT ABOUT CENTRAL": "WHAT ABOUT CENTRAL",
}
SCHEME_COMMANDS = {"ASK PM KISAN": "PM_KISAN", "ASK MAHADBT": "MAHADBT"}
TOPIC_SOURCES = {
    "PM_KISAN": "PM-KISAN official source: pmkisan.gov.in.",
    "MAHADBT": "MahaDBT official source: mahadbt.maharashtra.gov.in.",
    "MANDI": "Mandi source: AGMARKNET at data.gov.in. Replies marked Sample use bundled demo prices.",
    "RAIL": "Official suburban timetables: cr.indianrailways.gov.in. Live delay data is unavailable here.",
    "WATER": "Municipal sources: thanecity.gov.in for Thane and portal.mcgm.gov.in for Mumbai. No live feed is connected.",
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

    if not cmd.startswith("FOLLOWUP ") and any(k in cmd for k in ("KANDA", "MANDI", "ONION", "TOMATO", "POTATO", "BHAV", "LASALGAON", "PUNE", "VASHI")):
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

    if not cmd.startswith("FOLLOWUP ") and any(k in cmd for k in ("RAIL", "TRAIN", "LOCAL", "THANE", "CSMT", "CENTRAL", "HARBOUR", "WESTERN")):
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

    if not cmd.startswith("FOLLOWUP ") and any(k in cmd for k in ("WATER", "PANI", "PAANI", "WARD", "WAGLE", "TMC", "BMC")):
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


class AgmarknetError(Exception):
    """An upstream failure with a message safe to display without the API key."""


def fetch_live_agmarknet(
    commodity: str, market: str = "", *, diagnose: bool = False,
) -> dict[str, Any] | None:
    """Look up a dated market record, optionally reporting upstream failures."""
    if not DATA_GOV_API_KEY:
        return None
    params = {
        "api-key": DATA_GOV_API_KEY,
        "format": "json",
        "limit": "20",
        "filters[commodity]": commodity.title(),
    }
    if market:
        params["filters[market]"] = market.title()

    url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "MissedCallCloud/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12.0 if diagnose else 4.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            records = payload.get("records") if isinstance(payload, dict) else None
            if not isinstance(records, list):
                raise AgmarknetError("The API response did not contain a records list.")
            matches = []
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                if str(rec.get("commodity", "")).strip().casefold() != commodity.casefold():
                    continue
                if market and str(rec.get("market", "")).strip().casefold() != market.casefold():
                    continue
                try:
                    date = datetime.strptime(rec["arrival_date"], "%d/%m/%Y")
                    price = Decimal(str(rec["modal_price"]))
                except (KeyError, TypeError, ValueError, InvalidOperation):
                    continue
                if price.is_finite() and price > 0:
                    matches.append((date, rec))
            if matches:
                _, latest = max(matches, key=lambda match: match[0])
                return {**latest, "source": "DATA_GOV_IN_LIVE"}
    except HTTPError as exc:
        if diagnose:
            raise AgmarknetError(f"data.gov.in returned HTTP {exc.code}.") from None
    except (URLError, TimeoutError):
        if diagnose:
            raise AgmarknetError("Could not reach data.gov.in or the request timed out.") from None
    except (ValueError, AgmarknetError):
        if diagnose:
            raise AgmarknetError("data.gov.in returned an unexpected response format.") from None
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
        sample = AGMARKNET_FALLBACKS.get((commodity, market))
        if sample:
            return sample
        return {"commodity": commodity, "market": market, "source": "UNAVAILABLE"}

    if intent == "RAIL":
        area, portal = RAIL_CORRIDORS[params["corridor"]]
        return {"source": "UNAVAILABLE", "reply": f"{area}: Live suburban status unavailable. Official timetable: {portal}."}

    if intent == "WATER":
        area, portal = WATER_WARDS[params["ward"]]
        return {"source": "UNAVAILABLE", "reply": f"{area}: No verified water notice in this service. Check {portal}."}

    query = params["query"]
    if query == "HELP":
        return {
            "source": "OFFICIAL_GUIDANCE",
            "reply": "Try ASK PM KISAN, ASK MAHADBT or KANDA LASALGAON. After a reply, text HOW MUCH? or SOURCE?",
        }
    if query.startswith("CHAT ") and query[5:] in SCHEME_COMMANDS:
        scheme = SCHEME_COMMANDS[query[5:]]
        topic = "PM-KISAN" if scheme == "PM_KISAN" else "MahaDBT"
        summary = "Income support for eligible farmers." if scheme == "PM_KISAN" else "Maharashtra student scholarships."
        return {"source": "OFFICIAL_GUIDANCE", "reply": f"{topic}: {summary} Reply HOW MUCH? or HOW DO I APPLY?"}
    if query.startswith("FOLLOWUP "):
        scheme, _, question = query[9:].partition(" ")
        reply = TOPIC_SOURCES.get(scheme) if question == "SOURCE" else WELFARE_FOLLOWUPS.get(scheme, {}).get(question)
        if question == "WHEN":
            reply = {
                "RAIL": "No verified departure time or live delay is available here. Check the official railway timetable.",
                "WATER": "No verified water notice is available here, so I cannot confirm a time.",
            }.get(scheme)
        if not reply:
            reply = (
                "Try SOURCE, or start another topic with KANDA LASALGAON, RAIL CENTRAL, PANI WARD 4 or ASK PM KISAN."
                if scheme != "NONE" else
                "Start a topic first: KANDA LASALGAON, RAIL CENTRAL, PANI WARD 4 or ASK PM KISAN."
            )
        return {"source": "OFFICIAL_GUIDANCE", "reply": reply}
    scheme = "DEFAULT"
    if "KISAN" in query:
        scheme = "PM_KISAN"
    elif "DBT" in query or "SCHOLAR" in query:
        scheme = "MAHADBT"
    return {"source": "OFFICIAL_GUIDANCE", "reply": WELFARE_KB[scheme]}


def build_deterministic_fallback_reply(intent: str, data: dict[str, Any], lang_mode: str) -> str:
    """Deterministic grounded fallback if Bedrock is unavailable or throttled."""
    is_deva = lang_mode.endswith("-deva")
    if intent == "MANDI":
        if data.get("source") == "UNAVAILABLE":
            lookup = f"{data['market']} {data['commodity']}"
            if is_deva:
                return f"{lookup}: दर उपलब्ध नाही."
            if lang_mode == "mr-latn":
                return f"{lookup}: Bhav uplabdh nahi."
            if lang_mode == "hi-latn":
                return f"{lookup}: Bhav uplabdh nahin."
            return f"{lookup}: Price unavailable."
        mkt = data.get("market", "Lasalgaon")
        comm = data.get("commodity", "Onion")
        modal = data["modal_price"]
        if is_deva:
            return f"{mkt} {comm}: दर ₹{modal}/क्विं {data['arrival_date']}."
        return f"{mkt} {comm} ({data['arrival_date']}): Modal Rs{modal}/qtl."

    return data["reply"]
