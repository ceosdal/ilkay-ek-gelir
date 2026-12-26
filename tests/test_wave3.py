from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from departments.community_closer import build_comment_reply, build_inbox_reply, classify_text
from departments.media_factory.video_engine import build_subtitles, subtitles_to_ass, subtitles_to_srt
from departments.social_publisher import build_publish_queue, render_platform_copy


class Wave3SmokeTests(unittest.TestCase):
    def test_video_subtitles_are_generated(self) -> None:
        cues = build_subtitles('Bu bir kısa video testidir ve altyazı üretmelidir.', language='tr')
        self.assertGreaterEqual(len(cues), 1)
        srt = subtitles_to_srt(cues)
        ass = subtitles_to_ass(cues, 'Test')
        self.assertIn('1', srt)
        self.assertIn('[Events]', ass)

    def test_social_publisher_builds_queue(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content': {
                'topic': 'Shopier paket',
                'caption': 'Kısa ve net açıklama',
                'cta': 'Detaylar için linke bak',
                'hashtags': ['#kit', '#rehber'],
            },
            'schedule': {'schedule': [{'publish_at': '2026-01-01T10:14:00Z'} for _ in range(6)]},
        }
        shopier = {
            'primary_product': {'name': 'Mini Audit', 'conversion_url': 'https://example.com/shop'},
            'page': {'short_description': 'Kısa değer özeti', 'conversion_url': 'https://example.com/shop'},
        }
        queue = build_publish_queue(manifest, shopier, social_accounts=[])
        self.assertEqual(len(queue), 6)
        self.assertTrue(any(item.platform == 'facebook' for item in queue))
        self.assertTrue(any('https://example.com/shop' in item.link for item in queue))
        self.assertTrue(render_platform_copy(manifest, shopier))

    def test_community_closer_classifies_hot_lead(self) -> None:
        category, keyword = classify_text('KİT fiyatı kaç, link atar mısın?')
        self.assertEqual(category, 'Sıcak Satış')
        self.assertEqual(keyword, 'hot')

        shopier = {
            'primary_product': {'name': 'Mini Audit', 'conversion_url': 'https://example.com/shop', 'short_description': 'Kısa açıklama'},
            'page': {'short_description': 'Kısa açıklama', 'conversion_url': 'https://example.com/shop'},
        }
        action = build_comment_reply({'channel': 'comment', 'text': 'REHBER istiyorum'}, shopier)
        self.assertIn('example.com/shop', action.reply)
        inbox_action = build_inbox_reply({'channel': 'inbox', 'text': 'fiyat nedir?'}, shopier)
        self.assertIn('example.com/shop', inbox_action.reply)


if __name__ == '__main__':
    unittest.main()
