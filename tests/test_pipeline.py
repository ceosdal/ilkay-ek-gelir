from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import approval_queue
import platform_adapters
import quality_gate
import repurpose_engine
import scheduler
import state_store
from runtime import write_json


class PipelineSmokeTests(unittest.TestCase):
    def test_platform_variants_include_expected_channels(self) -> None:
        payload = {
            "topic": "Shopify magaza",
            "caption": "Guven veren kisa aciklama",
            "cta": "Detaylar icin baglantiyi incele.",
            "hashtags": ["#shopify", "#growth"],
            "script": "Bu bir test scriptidir ve yeterince uzundur.",
        }
        variants = platform_adapters.build_platform_variants(payload)
        self.assertIn("instagram", variants)
        self.assertIn("tiktok", variants)
        self.assertIn("linkedin", variants)
        self.assertIn("x", variants)
        self.assertIn("youtube_shorts", variants)
        self.assertTrue(variants["instagram"]["caption"])
        self.assertTrue(variants["linkedin"]["caption"])

    def test_quality_gate_detects_spam_and_scores_content(self) -> None:
        payload = {
            "script": "Bedava hizli para kazan. Simdi satin al.",
            "caption": "Kolay para icin hemen basla.",
            "cta": "Simdi satin al",
            "hashtags": ["#spam"],
        }
        scored = quality_gate.score_content(payload)
        self.assertLess(scored["score"], 100)
        self.assertTrue(any("Spam" in warning or "spam" in warning.lower() for warning in scored["warnings"]))

    def test_repurpose_bundle_has_core_sections(self) -> None:
        bundle = repurpose_engine.build_repurpose_bundle(
            {
                "topic": "LinkedIn lead",
                "script": "Bu bir test metnidir ve yeterince uzundur.",
                "caption": "Kisa test caption.",
                "hashtags": ["#lead"],
            }
        )
        for key in ["carousel", "newsletter", "email", "thread", "story", "thumbnail", "first_comment"]:
            self.assertIn(key, bundle)

    def test_scheduler_returns_five_publish_rows(self) -> None:
        payload = {
            "platform_variants": platform_adapters.build_platform_variants(
                {
                    "topic": "Test konu",
                    "caption": "Caption",
                    "cta": "CTA",
                    "hashtags": ["#test"],
                    "script": "Bu bir test scriptidir ve yeterince uzundur.",
                }
            )
        }
        schedule_rows = scheduler.build_schedule(payload, "2026-01-01")
        self.assertEqual(len(schedule_rows), 5)
        self.assertEqual(schedule_rows[0]["date"], "2026-01-01")
        self.assertEqual(schedule_rows[-1]["date"], "2026-01-05")

    def test_approval_queue_replaces_same_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_path = approval_queue.QUEUE_PATH
            approval_queue.QUEUE_PATH = Path(tmpdir) / "approval_queue.json"
            try:
                approval_queue.add_item({"id": "sample", "title": "First", "status": "pending"})
                approval_queue.add_item({"id": "sample", "title": "Updated", "status": "approved"})
                summary = approval_queue.build_summary()
                self.assertEqual(summary["count"], 1)
                self.assertEqual(summary["approved"][0]["title"], "Updated")
            finally:
                approval_queue.QUEUE_PATH = old_path

    def test_state_store_dedupes_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_path = state_store.STATE_FILES["signals"]
            state_store.STATE_FILES["signals"] = Path(tmpdir) / "signals.json"
            try:
                state_store.remember_signals([
                    {"title": "Trend A", "source": "feed-1"},
                    {"title": "Trend A", "source": "feed-1"},
                ])
                stored = state_store.load_state("signals", [])
                self.assertEqual(len(stored), 1)
            finally:
                state_store.STATE_FILES["signals"] = old_path

    def test_write_json_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "data.json"
            write_json(path, {"ok": True})
            self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
