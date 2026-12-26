from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from runtime import read_json, write_text


REQUIRED_SECTIONS = [
    'brands',
    'brand_voice',
    'social_accounts',
    'signals',
    'content',
    'content_review',
    'repurpose',
    'schedule',
    'publish_plan',
    'campaign_plan',
    'deals',
    'outreach',
    'inbox',
    'analytics',
    'focus_plan',
    'healthcheck',
    'strategy_report',
    'product_factory',
    'revenue_optimizer',
    'learning_loop',
    'shopier',
    'gatekeeper',
    'media_bundle',
    'video_bundle',
    'social_publish',
    'community_closer',
]



def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)



def _any_publish_dir(today: str) -> Path | None:
    ready = Path('output') / 'ready_to_publish' / today
    quarantine = Path('output') / 'quarantine' / today
    if ready.exists():
        return ready
    if quarantine.exists():
        return quarantine
    return None



def validate(today: str) -> dict[str, Any]:
    output_dir = Path('output')
    manifest = read_json(output_dir / f'manifest_{today}.json', {})
    _assert(isinstance(manifest, dict), 'manifest missing or invalid')

    for section in REQUIRED_SECTIONS:
        _assert(section in manifest, f'manifest missing section: {section}')

    content = manifest.get('content', {})
    publish_plan = manifest.get('publish_plan', {})
    focus_plan = manifest.get('focus_plan', {})
    healthcheck = manifest.get('healthcheck', {})
    campaign_plan = manifest.get('campaign_plan', {})
    brand_voice = manifest.get('brand_voice', {})
    content_review = manifest.get('content_review', {})
    strategy_report = manifest.get('strategy_report', {})
    product_factory = manifest.get('product_factory', {})
    revenue_optimizer = manifest.get('revenue_optimizer', {})
    learning_loop = manifest.get('learning_loop', {})
    gatekeeper = manifest.get('gatekeeper', {})
    shopier = manifest.get('shopier', {})
    media_bundle = manifest.get('media_bundle', {})
    video_bundle = manifest.get('video_bundle', {})
    social_publish = manifest.get('social_publish', {})
    community_closer = manifest.get('community_closer', {})

    _assert(isinstance(content, dict), 'content section invalid')
    _assert(bool(content.get('topic')), 'content topic missing')
    _assert(manifest.get('content_quality', {}).get('score', 0) >= 0, 'content score invalid')
    _assert(isinstance(publish_plan.get('items', []), list), 'publish_plan items invalid')
    _assert(publish_plan.get('item_count', len(publish_plan.get('items', []))) == len(publish_plan.get('items', [])), 'publish_plan count mismatch')
    _assert(isinstance(focus_plan.get('plan', []), list), 'focus plan invalid')
    _assert(len(focus_plan.get('plan', [])) == 7, 'focus plan should contain 7 days')
    _assert('ok' in healthcheck, 'healthcheck missing ok flag')
    _assert(isinstance(campaign_plan.get('campaign', []), list), 'campaign plan invalid')
    _assert(len(campaign_plan.get('campaign', [])) == 7, 'campaign plan should contain 7 days')
    _assert(isinstance(brand_voice, dict), 'brand voice invalid')
    _assert(isinstance(content_review, dict), 'content review invalid')
    _assert(isinstance(strategy_report, dict), 'strategy report invalid')
    _assert(isinstance(product_factory.get('products', []), list), 'product factory invalid')
    _assert(len(product_factory.get('products', [])) >= 1, 'product factory should contain at least one product')
    _assert('revenue_score' in revenue_optimizer, 'revenue optimizer missing score')
    _assert('next_experiments' in learning_loop, 'learning loop missing experiments')
    _assert('status' in gatekeeper, 'gatekeeper missing status')
    _assert(gatekeeper.get('status') in {'ready_to_publish', 'quarantine'}, 'gatekeeper status invalid')
    _assert(isinstance(shopier, dict), 'shopier bundle invalid')
    _assert(bool(shopier.get('primary_product', {})), 'shopier primary product missing')
    _assert(isinstance(media_bundle, dict), 'media bundle invalid')
    _assert(isinstance(video_bundle, dict), 'video bundle invalid')
    _assert(isinstance(social_publish, dict), 'social publish bundle invalid')
    _assert(isinstance(community_closer, dict), 'community closer bundle invalid')

    publish_dir = _any_publish_dir(today)
    _assert(publish_dir is not None, 'ready_to_publish or quarantine directory missing')

    return {
        'date': today,
        'valid': True,
        'manifest_keys': sorted(manifest.keys()),
        'publish_item_count': len(publish_plan.get('items', [])),
        'focus_days': len(focus_plan.get('plan', [])),
        'campaign_days': len(campaign_plan.get('campaign', [])),
        'product_count': len(product_factory.get('products', [])),
        'healthcheck_ok': bool(healthcheck.get('ok', False)),
        'content_review_score': int(content_review.get('score', 0) or 0),
        'strategy_score': int(strategy_report.get('score', 0) or 0),
        'revenue_score': int(revenue_optimizer.get('revenue_score', 0) or 0),
        'gatekeeper_status': str(gatekeeper.get('status', '')),
        'publish_dir': str(publish_dir),
        'shopier_product': str(shopier.get('primary_product', {}).get('name', '')),
        'video_status': str(video_bundle.get('status', '')),
        'social_publish_results': len(social_publish.get('results', [])) if isinstance(social_publish.get('results', []), list) else 0,
        'community_actions': len(community_closer.get('actions', [])) if isinstance(community_closer.get('actions', []), list) else 0,
    }



def main() -> None:
    parser = argparse.ArgumentParser(description='Validate the pipeline outputs for a given date.')
    parser.add_argument('--date', required=True, help='Processing date in YYYY-MM-DD format.')
    args = parser.parse_args()

    result = validate(args.date)
    out_path = Path('output') / f'validation_{args.date}.json'
    out_md = Path('output') / f'validation_{args.date}.md'
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    write_text(
        out_md,
        '\n'.join(
            [
                f'# Validation ({args.date})',
                '',
                f"- valid: {result['valid']}",
                f"- gatekeeper: {result['gatekeeper_status']}",
                f"- publish items: {result['publish_item_count']}",
                f"- focus days: {result['focus_days']}",
                f"- campaign days: {result['campaign_days']}",
                f"- product count: {result['product_count']}",
                f"- healthcheck ok: {result['healthcheck_ok']}",
                f"- content review score: {result['content_review_score']}",
                f"- strategy score: {result['strategy_score']}",
                f"- revenue score: {result['revenue_score']}",
                f"- shopier product: {result['shopier_product']}",
                f"- video status: {result['video_status']}",
                f"- social publish results: {result['social_publish_results']}",
                f"- community actions: {result['community_actions']}",
                f"- publish dir: {result['publish_dir']}",
            ]
        )
        + '\n',
    )
    print(f'Validation OK: {out_path}')


if __name__ == '__main__':
    main()
