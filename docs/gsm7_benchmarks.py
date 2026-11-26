"""Reproducible GSM-7 vs. UCS-2 benchmark & unit-test suite for MissedCall Cloud.

Proves the Unicode Rupee (₹, U+20B9) billing trap and validates 1-segment
enforcement across 20 Hinglish, Marathi, and English feature-phone prompts.
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "worker")))

from gsm_guard import count_gsm7_septets, measure_raw_sms, sanitize_and_fit_sms  # noqa: E402


class TestGsmGuard(unittest.TestCase):
    def test_rupee_u20b9_trap_doubles_cost(self) -> None:
        # 119 chars + 5 char footer = 124 chars with '₹' -> UCS-2 -> 2 segments (ceil(124/67))
        raw_trap = (
            "Lasalgaon Kanda (26 Nov): Modal ₹2150/qtl (Min 1800, Max 2400). "
            "Kalpeksha +₹120. Pudhche update: SMS KANDA."
        )
        raw_metrics = measure_raw_sms(raw_trap + " -MCC")
        self.assertEqual(raw_metrics["encoding"], "UCS-2")
        self.assertEqual(raw_metrics["segments"], 2)

        guarded = sanitize_and_fit_sms(raw_trap, allow_unicode=False)
        self.assertEqual(guarded["encoding"], "GSM-7")
        self.assertEqual(guarded["segments"], 1)
        self.assertEqual(guarded["raw_encoding"], "UCS-2")
        self.assertEqual(guarded["raw_segments"], 2)
        self.assertEqual(guarded["saved_segments_vs_raw"], 1)
        self.assertLessEqual(guarded["units"], 160)
        self.assertIn("Rs2150", guarded["text"])
        self.assertNotIn("₹", guarded["text"])

    def test_verbose_devanagari_3_segment_trap(self) -> None:
        verbose_mr = (
            "लासलगाव कांदा बाजारभाव (२६ नोव्हें): सरासरी दर ₹२१५० प्रति क्विंटल "
            "(किमान ₹१८००, कमाल ₹२४००). कालपेक्षा भाव ₹१२० ने वाढले आहेत. "
            "पुढील माहितीसाठी KANDA पाठवा."
        )
        raw_metrics = measure_raw_sms(verbose_mr + " -MCC")
        self.assertEqual(raw_metrics["encoding"], "UCS-2")
        self.assertGreaterEqual(raw_metrics["segments"], 3)

        guarded = sanitize_and_fit_sms(verbose_mr, allow_unicode=True)
        self.assertEqual(guarded["encoding"], "UCS-2")
        self.assertEqual(guarded["segments"], 1)
        self.assertLessEqual(guarded["units"], 70)
        self.assertGreaterEqual(guarded["saved_segments_vs_raw"], 2)

    def test_extended_gsm7_septets_counted_as_two(self) -> None:
        # Each '{' or '[' or '€' is 2 septets
        msg = "Rate {2150} [Lasalgaon] ~1800-2400 | €20"
        self.assertGreater(count_gsm7_septets(msg), len(msg))
        guarded = sanitize_and_fit_sms(msg * 5, allow_unicode=False)
        self.assertEqual(guarded["encoding"], "GSM-7")
        self.assertEqual(guarded["segments"], 1)
        self.assertLessEqual(count_gsm7_septets(str(guarded["text"])), 160)

    def test_twenty_indic_sms_prompts_stay_single_segment(self) -> None:
        prompts = [
            ("Lasalgaon Kanda: Modal ₹2150/qtl (Min 1800, Max 2400) 🧅", False),
            ("Pune Tomato: Modal ₹1400/qtl (Min 900, Max 1700) – fresh arrival", False),
            ("Vashi Potato: ₹1850/qtl — steady demand today!", False),
            ("Central Rail: Thane–CSMT Fast 8 mins late; next 08:47 AM fast on PF 4.", False),
            ("Harbour Line: CSMT-Panvel running on time. No megablock today.", False),
            ("Thane Ward 4 (Wagle): Water supply 6:30–8:30 AM. 10% cut Fri 10 AM.", False),
            ("BMC K-West: Morning supply 6:00 AM–8:15 AM normal pressure.", False),
            ("PM-KISAN: ₹2000 18th installment credited. Check e-KYC at CSC.", False),
            ("MahaDBT Scholarship: Aadhar-bank seeding required before 30 Nov.", False),
            ("Nashik Grape Mandi: Modal ₹4200/qtl (Min 3500, Max 4900).", False),
            ("Solapur Tur Dal: ₹9800/qtl — MSP ₹7550/qtl active.", False),
            ("Dadar–Thane Slow: Slight 5 min delay due to signal check at Mulund.", False),
            ("Kalyan Fast: 09:12 AM from Thane PF 6 (12-car AC local).", False),
            ("Wagle Estate: Pipeline repair complete; full pressure from 5 PM.", False),
            ("Kisan Credit Card: 4% interest subvention on timely crop loan.", False),
            ("लासलगाव कांदा: सरासरी दर ₹2150/क्विंटल (1800-2400).", True),
            ("ठाणे-CSMT रेल्वे: 8 मिनिटे उशीर; पुढची फास्ट 08:47 AM PF 4 वर.", True),
            ("प्रभाग 4 पाणीपुरवठा: सकाळी 6:30-8:30. शुक्रवारी 10% कपात.", True),
            ("PM-KISAN: वार्षिक ₹6000 (3 हप्ते). e-KYC आवश्यक.", True),
            ("पुणे टोमॅटो: आजचा भाव ₹1400/क्विंटल (900-1700).", True),
        ]
        self.assertEqual(len(prompts), 20)
        for text, allow_unicode in prompts:
            res = sanitize_and_fit_sms(text, allow_unicode=allow_unicode)
            self.assertEqual(res["segments"], 1, f"Failed 1-seg cap for: {text}")
            if allow_unicode:
                self.assertEqual(res["encoding"], "UCS-2")
                self.assertLessEqual(res["units"], 70)
            else:
                self.assertEqual(res["encoding"], "GSM-7")
                self.assertLessEqual(res["units"], 160)


if __name__ == "__main__":
    unittest.main(verbosity=2)
