"""Deterministic GSM-7 / UCS-2 SMS Compression Guard.

Prevents accidental Unicode (e.g. '₹' U+20B9, smart quotes, emojis) from flipping
SMS encoding from 160-septet GSM-7 to 70-char UCS-2 and doubling/tripling telecom costs.
"""

from __future__ import annotations

import math
import re

# Standard 3GPP TS 23.038 GSM 7-bit default alphabet (1 septet each)
GSM7_BASIC: frozenset[str] = frozenset(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)

# GSM-7 extension table characters (escaped with 0x1B, consume 2 septets each)
GSM7_EXT: frozenset[str] = frozenset("^{}\\[~]|€")

UNICODE_REPLACEMENTS: dict[str, str] = {
    "₹": "Rs",
    "–": "-",
    "—": "-",
    "−": "-",
    "‘": "'",
    "’": "'",
    "‚": "'",
    "“": '"',
    "”": '"',
    "„": '"',
    "…": "...",
    "•": "-",
    "\u00a0": " ",
}


def count_gsm7_septets(text: str) -> int:
    """Return exact GSM-7 septet count, counting extension characters as 2 septets."""
    return sum(2 if ch in GSM7_EXT else 1 for ch in text)


def measure_raw_sms(text: str) -> dict[str, int | str]:
    """Measure encoding and billed segments of an unsanitized SMS payload."""
    normalized = re.sub(r"\s+", " ", text).strip()
    is_gsm7 = all(ch in GSM7_BASIC or ch in GSM7_EXT for ch in normalized)
    if is_gsm7:
        units = count_gsm7_septets(normalized)
        if units == 0:
            segments = 1
        elif units <= 160:
            segments = 1
        else:
            segments = math.ceil(units / 153)
        return {"encoding": "GSM-7", "units": units, "segments": segments}

    units = len(normalized)
    if units == 0:
        segments = 1
    elif units <= 70:
        segments = 1
    else:
        segments = math.ceil(units / 67)
    return {"encoding": "UCS-2", "units": units, "segments": segments}


def sanitize_and_fit_sms(
    text: str,
    allow_unicode: bool = False,
    footer: str = " -MCC",
) -> dict[str, int | str]:
    """Deterministically sanitize and cap an SMS reply to strictly 1 billed segment.

    Args:
        text: Raw reply text (e.g. from Amazon Bedrock Nova Micro).
        allow_unicode: False for Romanized GSM-7 (<=160 septets), True for native
            Devanagari UCS-2 (<=70 chars).
        footer: Static brand/DLT footer appended to every message.

    Returns:
        Dictionary with sanitized text, final encoding/units/segments, and
        pre-guard raw encoding/segments comparison.
    """
    clean_raw = re.sub(r"\s+", " ", text).strip()
    raw_with_footer = f"{clean_raw.rstrip(' ,.;:')}{footer}" if clean_raw else footer.strip()
    raw_metrics = measure_raw_sms(raw_with_footer)

    if not allow_unicode:
        clean = clean_raw
        for src, dst in UNICODE_REPLACEMENTS.items():
            clean = clean.replace(src, dst)
        clean = "".join(ch for ch in clean if ch in GSM7_BASIC or ch in GSM7_EXT)
        clean = re.sub(r"\s+", " ", clean).strip()

        footer_septets = count_gsm7_septets(footer)
        budget = 160 - footer_septets
        out: list[str] = []
        septets = 0
        for ch in clean:
            cost = 2 if ch in GSM7_EXT else 1
            if septets + cost > budget:
                break
            out.append(ch)
            septets += cost

        body = "".join(out).rstrip(" ,.;:")
        final_msg = f"{body}{footer}" if body else footer.strip()
        total_septets = count_gsm7_septets(final_msg)
        raw_segments = int(raw_metrics["segments"])
        return {
            "text": final_msg,
            "encoding": "GSM-7",
            "units": total_septets,
            "segments": 1,
            "raw_encoding": str(raw_metrics["encoding"]),
            "raw_units": int(raw_metrics["units"]),
            "raw_segments": raw_segments,
            "saved_segments_vs_raw": max(0, raw_segments - 1),
        }

    # Strict 1-segment native Indic UCS-2 cap (<= 70 chars including footer)
    budget = 70 - len(footer)
    body = clean_raw[:budget].rstrip(" ,.;:")
    final_msg = f"{body}{footer}" if body else footer.strip()
    raw_segments = int(raw_metrics["segments"])
    return {
        "text": final_msg,
        "encoding": "UCS-2",
        "units": len(final_msg),
        "segments": 1,
        "raw_encoding": str(raw_metrics["encoding"]),
        "raw_units": int(raw_metrics["units"]),
        "raw_segments": raw_segments,
        "saved_segments_vs_raw": max(0, raw_segments - 1),
    }
