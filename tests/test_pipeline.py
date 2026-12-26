from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / 'scripts'
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import approval_queue
import brand_voice
import campaign_planner
import content_review
import focus_planner
import healthcheck
import learning_loop
import notifier
import platform_adapters
import product_factory
import quality_gate
import revenue_optimizer
import repurpose_engine
import scheduler
import state_store
import strategy_report
from runtime import write_json


class PipelineSmokeTests(unittest.TestCase):
    def test_platform_variants_include_expected_channels(self) -> None:
        payload = {
            'topic': 'Shopify magaza',
            'caption': 'Guven veren kisa aciklama',
            'cta': 'Detaylar icin baglantiyi incele.',
            'hashtags': ['#shopify', '#growth'],
            'script': 'Bu bir test scriptidir ve yeterince uzundur.',
        }
        variants = platform_adapters.build_platform_variants(payload)
        self.assertIn('instagram', variants)
        self.assertIn('tiktok', variants)
        self.assertIn('linkedin', variants)
        self.assertIn('x', variants)
        self.assertIn('youtube_shorts', variants)
        self.assertTrue(variants['instagram']['caption'])
        self.assertTrue(variants['linkedin']['caption'])

    def test_brand_voice_builds_consistent_voice(self) -> None:
        voice = brand_voice.build_voice(
            [
                {'brand_name': 'Velrix', 'industry': 'AI', 'voice': 'premium ve net', 'active': 'true'},
                {'brand_name': 'Velrix Media', 'industry': 'Marketing', 'voice': 'samimi', 'active': 'false'},
            ]
        )
        self.assertIn('premium', voice['tone'].lower())
        self.assertEqual(voice['active_brand_count'], 1)
        self.assertGreaterEqual(len(voice['hooks']), 1)

    def test_product_factory_builds_three_products(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content': {'topic': 'Shopify magaza'},
            'focus_plan': {'top_topic': 'Shopify magaza', 'top_sector': 'E-ticaret'},
            'strategy_report': {'score': 84},
            'outreach': {'count': 5},
            'deals': {'count': 2},
        }
        voice_pack = {'voice': {'tone': 'güven veren, net'}}
        review_pack = {'score': 82}
        payload = product_factory.build_products(manifest, voice_pack, review_pack)
        self.assertEqual(len(payload['products']), 3)
        self.assertTrue(payload['primary_product']['name'])

    def test_revenue_optimizer_prioritizes_lane(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content_review': {'score': 81},
            'strategy_report': {'score': 88},
            'outreach': {'count': 7},
            'deals': {'count': 2},
            'approvals': {'pending_count': 1},
            'campaign_plan': {'campaign': [1, 2, 3]},
            'focus_plan': {'top_topic': 'Shopify magaza', 'top_sector': 'E-ticaret'},
        }
        product_pack = {
            'products': [{'name': 'Demo Product', 'price_tl': 3990, 'sales_hook': 'Demo hook', 'channel': 'Shopify'}],
            'primary_product': {'name': 'Demo Product', 'price_tl': 3990, 'sales_hook': 'Demo hook', 'channel': 'Shopify'},
        }
        strategy_pack = {'score': 88}
        payload = revenue_optimizer.build_plan(manifest, product_pack, strategy_pack)
        self.assertIn('revenue_score', payload)
        self.assertGreaterEqual(payload['revenue_score'], 0)
        self.assertGreaterEqual(len(payload['actions']), 3)

    def test_learning_loop_builds_focus_shift(self) -> None:
        runs = [
            {'content_quality': 88, 'content_review_score': 80, 'revenue_score': 65, 'strategy_score': 90, 'lead_count': 6, 'deals_count': 1, 'campaign_days': 7, 'content_topic': 'Shopify magaza'},
            {'content_quality': 90, 'content_review_score': 84, 'revenue_score': 68, 'strategy_score': 92, 'lead_count': 5, 'deals_count': 2, 'campaign_days': 7, 'content_topic': 'Shopify magaza'},
        ]
        manifest = {'date': '2026-01-01', 'content': {'topic': 'Shopify magaza'}, 'focus_plan': {'top_topic': 'Shopify magaza', 'top_sector': 'E-ticaret'}}
        revenue_pack = {'primary_lane': 'product_launch', 'focus_topic': 'Shopify magaza', 'focus_sector': 'E-ticaret', 'revenue_score': 68}
        product_pack = {'products': [{'name': 'Demo Product'}]}
        strategy_pack = {'score': 90}
        payload = learning_loop.build_loop(runs, manifest, revenue_pack, product_pack, strategy_pack)
        self.assertIn('focus_shift', payload)
        self.assertIn('next_experiments', payload)
        self.assertGreaterEqual(len(payload['next_experiments']), 1)

    def test_quality_gate_detects_spam_and_scores_content(self) -> None:
        payload = {
            'script': 'Bedava hizli para kazan. Simdi satin al.',
            'caption': 'Kolay para icin hemen basla.',
            'cta': 'Simdi satin al',
            'hashtags': ['#spam'],
        }
        scored = quality_gate.score_content(payload)
        self.assertLess(scored['score'], 100)
        self.assertTrue(any('Spam' in warning or 'spam' in warning.lower() for warning in scored['warnings']))

    def test_content_review_flags_voice_mismatch(self) -> None:
        content = {
            'topic': 'Shopify magaza',
            'script': 'Bu bir test metnidir ve yeterince uzundur.',
            'caption': 'Kisa ve net bir metin.',
            'cta': 'Baglantiyi incele.',
            'hashtags': ['#shopify'],
        }
        voice = {'avoid': ['spam dili'], 'tone': 'güven veren, net'}
        result = content_review.review(content, voice)
        self.assertIn('score', result)
        self.assertGreaterEqual(result['score'], 0)

    def test_repurpose_bundle_has_core_sections(self) -> None:
        bundle = repurpose_engine.build_repurpose_bundle(
            {
                'topic': 'LinkedIn lead',
                'script': 'Bu bir test metnidir ve yeterince uzundur.',
                'caption': 'Kisa test caption.',
                'hashtags': ['#lead'],
            }
        )
        for key in ['carousel', 'newsletter', 'email', 'thread', 'story', 'thumbnail', 'first_comment']:
            self.assertIn(key, bundle)

    def test_scheduler_returns_five_publish_rows(self) -> None:
        payload = {
            'platform_variants': platform_adapters.build_platform_variants(
                {
                    'topic': 'Test konu',
                    'caption': 'Caption',
                    'cta': 'CTA',
                    'hashtags': ['#test'],
                    'script': 'Bu bir test scriptidir ve yeterince uzundur.',
                }
            )
        }
        schedule_rows = scheduler.build_schedule(payload, '2026-01-01')
        self.assertEqual(len(schedule_rows), 5)
        self.assertEqual(schedule_rows[0]['date'], '2026-01-01')
        self.assertEqual(schedule_rows[-1]['date'], '2026-01-05')

    def test_focus_plan_contains_seven_days(self) -> None:
        analytics = {
            'top_topics': [('Shopify magaza', 3)],
            'top_sectors': [('E-ticaret', 4)],
            'top_signal_sources': [('feed-1', 2)],
            'recommendation': 'Tek konuya yuklen.',
        }
        manifest = {
            'date': '2026-01-01',
            'content': {'topic': 'Shopify magaza'},
            'outreach': {'count': 4},
            'deals': {'count': 2},
        }
        plan = focus_planner.build_focus_plan(analytics, manifest)
        self.assertEqual(len(plan['plan']), 7)
        self.assertEqual(plan['top_topic'], 'Shopify magaza')
        self.assertEqual(plan['top_sector'], 'E-ticaret')

    def test_campaign_plan_contains_seven_days(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content': {'topic': 'Shopify magaza'},
            'focus_plan': {'top_topic': 'Shopify magaza', 'top_sector': 'E-ticaret'},
            'analytics': {'recommendation': 'Tek konuya yuklen.'},
        }
        voice_pack = {'voice': {'tone': 'güven veren, net'}}
        review_pack = {'score': 87}
        plan = campaign_planner.build_campaign(manifest, voice_pack, review_pack)
        self.assertEqual(len(plan['campaign']), 7)
        self.assertEqual(plan['review_score'], 87)

    def test_strategy_report_combines_layers(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content': {'topic': 'Shopify magaza'},
            'focus_plan': {'top_topic': 'Shopify magaza', 'top_sector': 'E-ticaret'},
            'approvals': {'pending_count': 2},
            'healthcheck': {'ok': True},
            'warnings': [],
        }
        brand = {'voice': {'tone': 'güven veren, net'}}
        review = {'score': 82}
        campaign = {'campaign': [{'platform': 'Instagram', 'theme': 'Hook'}]}
        report = strategy_report.build_report(manifest, brand, review, campaign)
        self.assertIn('score', report)
        self.assertGreaterEqual(report['score'], 0)
        self.assertIn('next_steps', report)

    def test_healthcheck_reports_missing_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                Path('output').mkdir(parents=True, exist_ok=True)
                manifest = {
                    'content': {'topic': 'Test'},
                    'gatekeeper': {'status': 'quarantine'},
                    'content_quality': {'score': 90},
                }
                write_json(Path('output') / 'manifest_2026-01-01.json', manifest)
                result = healthcheck.healthcheck('2026-01-01')
                self.assertFalse(result['ok'])
                self.assertIn('missing: brands', result['issues'])
            finally:
                os.chdir(old_cwd)

    def test_notifier_message_contains_core_signals(self) -> None:
        manifest = {
            'date': '2026-01-01',
            'content': {'topic': 'Shopify magaza'},
            'focus_plan': {'top_topic': 'Shopify magaza'},
            'content_quality': {'score': 88},
            'gatekeeper': {'status': 'ready_to_publish', 'ready_to_publish': 1, 'quarantine': 0},
            'outreach': {'count': 5},
            'deals': {'count': 3},
            'healthcheck': {'ok': True},
            'next_best_action': 'Kisa video ile test et.',
            'shopier': {'primary_product': {'conversion_url': 'https://example.com'}}
        }
        message = notifier.build_message(manifest)
        self.assertIn('Shopify magaza', message)
        self.assertIn('Lead: 5', message)
        self.assertIn('Healthcheck: OK', message)
        self.assertIn('Gatekeeper: ready_to_publish', message)

    def test_approval_queue_replaces_same_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_path = approval_queue.QUEUE_PATH
            approval_queue.QUEUE_PATH = Path(tmpdir) / 'approval_queue.json'
            try:
                approval_queue.add_item({'id': 'sample', 'title': 'First', 'status': 'pending'})
                approval_queue.add_item({'id': 'sample', 'title': 'Updated', 'status': 'approved'})
                summary = approval_queue.build_summary()
                self.assertEqual(summary['count'], 1)
                self.assertEqual(summary['approved'][0]['title'], 'Updated')
            finally:
                approval_queue.QUEUE_PATH = old_path

    def test_state_store_dedupes_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_path = state_store.STATE_FILES['signals']
            state_store.STATE_FILES['signals'] = Path(tmpdir) / 'signals.json'
            try:
                state_store.remember_signals([
                    {'title': 'Trend A', 'source': 'feed-1'},
                    {'title': 'Trend A', 'source': 'feed-1'},
                ])
                stored = state_store.load_state('signals', [])
                self.assertEqual(len(stored), 1)
            finally:
                state_store.STATE_FILES['signals'] = old_path

    def test_write_json_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / 'data.json'
            write_json(path, {'ok': True})
            self.assertTrue(path.exists())


if __name__ == '__main__':
    unittest.main()
