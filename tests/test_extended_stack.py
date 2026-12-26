from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from departments.media_factory import build_media_bundle, build_pdf_kit, render_carousel_bundle
from departments.qa_gatekeeper import AutoGatekeeper, PublishCandidate, gate
from departments.shopier_commerce import build_product_offer, build_product_page_copy, sync_catalog


class ExtendedStackSmokeTests(unittest.TestCase):
    def test_gatekeeper_returns_decision(self) -> None:
        candidate = PublishCandidate(
            id="candidate-1",
            title="Shopier Dijital Paket",
            platform="instagram",
            language="tr",
            content="Bu ürün, organik büyümeyi destekleyen dijital bir pakettir. Kısa, net ve güven veren bir anlatım kullanır.",
            caption="Güven veren kısa açıklama.",
            cta="Detaylar için bağlantıyı incele.",
            hooks=["Tek fikir, tek fayda, tek aksiyon."],
            hashtags=["#shopier", "#dijitalurun"],
            links=[],
            source="test",
            metadata={"format": "reel"},
        )
        decision = gate(candidate, voice_pack={"voice": {"avoid": ["spam dili"], "cta_rules": ["tek aksiyon"], "hooks": ["Tek fikir, tek fayda, tek aksiyon."]}})
        self.assertIn(decision.status, {"ready_to_publish", "quarantine"})
        self.assertTrue(decision.report)

    def test_media_factory_renders_bundle(self) -> None:
        candidate = {
            "id": "media-1",
            "title": "Shopier Dijital Paket",
            "topic": "Shopier Dijital Paket",
            "caption": "Kısa, net ve güven veren bir açıklama.",
            "cta": "Profildeki bağlantıyı incele.",
            "hooks": ["Tek fikir, tek fayda."],
            "hashtags": ["#shopier", "#dijitalurun"],
        }
        voice_pack = {"voice": {"tone": "güven veren, net"}}
        product_page = {
            "title": "Shopier Dijital Paket",
            "short_description": "0 bütçeyle üretilebilen dijital paket.",
            "cta": "Hemen indir ve kullan",
            "includes": ["PDF", "PNG", "CTA metni"],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            bundle = build_media_bundle(candidate, voice_pack, product_page, out_dir=Path(tmpdir) / "media")
            self.assertTrue(Path(bundle.cover_png).exists())
            self.assertTrue(Path(bundle.story_png).exists())
            self.assertTrue(Path(bundle.pdf_path).exists())
            self.assertGreaterEqual(len(bundle.carousel_pngs), 3)

    def test_media_factory_pdf_and_carousel_helpers(self) -> None:
        frame = {
            "title": "Kısa Başlık",
            "subtitle": "Alt başlık",
            "body": ["Satır 1", "Satır 2"],
            "footer": "Kapanış",
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            png_path = tmpdir_path / "card.png"
            pdf_path = tmpdir_path / "kit.pdf"
            render_carousel_bundle(
                {"title": "Carousel Test", "caption": "Caption", "cta": "CTA", "hooks": ["Hook"], "hashtags": ["#test"]},
                {"voice": {"tone": "güven veren"}},
                {"title": "Demo Product", "short_description": "Demo", "includes": ["A", "B"]},
                tmpdir_path / "carousel",
                prefix="carousel-test",
            )
            self.assertTrue((tmpdir_path / "carousel").exists())
            build_pdf_kit([frame], pdf_path, title="Demo Kit", voice_pack={"voice": {"tone": "güven veren"}})
            self.assertTrue(pdf_path.exists())

    def test_shopier_catalog_builds_and_syncs(self) -> None:
        content = {
            "topic": "Shopier Dijital Paket",
            "caption": "Kısa ve net bir açıklama.",
            "cta": "Hemen incele.",
            "hashtags": ["#shopier"],
        }
        voice_pack = {"voice": {"tone": "güven veren, net", "cta_rules": ["tek aksiyon"], "avoid": ["spam dili"], "hooks": ["Tek fikir, tek fayda."]}}
        review_pack = {"score": 88}
        media_bundle = type("MediaBundleStub", (), {
            "cover_png": "/tmp/cover.png",
            "story_png": "/tmp/story.png",
            "square_png": "/tmp/square.png",
            "pdf_path": "/tmp/kit.pdf",
            "carousel_pngs": ["/tmp/slide1.png", "/tmp/slide2.png"],
        })()
        with tempfile.TemporaryDirectory() as tmpdir:
            from departments import shopier_commerce as sc

            old_catalog = sc.CATALOG_PATH
            old_output = sc.OUTPUT_CATALOG_PATH
            old_products = sc.PRODUCTS_DIR
            try:
                sc.CATALOG_PATH = Path(tmpdir) / "shopier_catalog.json"
                sc.OUTPUT_CATALOG_PATH = Path(tmpdir) / "output_catalog.json"
                sc.PRODUCTS_DIR = Path(tmpdir) / "products"
                product = build_product_offer(content, voice_pack, review_pack, media_bundle, index=1)
                page = build_product_page_copy(product, content, voice_pack)
                self.assertTrue(product.name)
                self.assertTrue(page["title"])
                result = sync_catalog(content, voice_pack, review_pack, media_bundle, index=1, path=sc.CATALOG_PATH)
                self.assertTrue(result["primary_product"])
                self.assertTrue(Path(sc.CATALOG_PATH).exists())
                self.assertTrue(Path(sc.OUTPUT_CATALOG_PATH).exists())
            finally:
                sc.CATALOG_PATH = old_catalog
                sc.OUTPUT_CATALOG_PATH = old_output
                sc.PRODUCTS_DIR = old_products


if __name__ == "__main__":
    unittest.main()
