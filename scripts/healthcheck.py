from __future__ import annotations

import argparse
import datetime
from pathlib import Path
from typing import Any

from runtime import read_json, write_json, write_text


REQUIRED_OUTPUTS = [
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
    'shopier_catalog',
    'manifest',
    'daily_summary',
    'social_publish',
    'community_closer',
    'video_bundle',
]



def _path(prefix: str, today: str) -> Path:
    if prefix == 'daily_summary':
        return Path('output') / f'daily_summary_{today}.md'
    return Path('output') / f'{prefix}_{today}.json'



def _publish_dir(today: str) -> tuple[Path, Path]:
    ready = Path('output') / 'ready_to_publish' / today
    quarantine = Path('output') / 'quarantine' / today
    return ready, quarantine



def healthcheck(today: str) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    files: dict[str, dict[str, Any]] = {}

    for prefix in REQUIRED_OUTPUTS:
        path = _path(prefix, today)
        exists = path.exists()
        files[prefix] = {'path': str(path), 'exists': exists}
        if not exists:
            issues.append(f'missing: {prefix}')

    ready_dir, quarantine_dir = _publish_dir(today)
    if not ready_dir.exists() and not quarantine_dir.exists():
        issues.append('publish directories missing')

    manifest = read_json(_path('manifest', today), {})
    if isinstance(manifest, dict) and manifest:
        content = manifest.get('content', {}) if isinstance(manifest.get('content', {}), dict) else {}
        gatekeeper = manifest.get('gatekeeper', {}) if isinstance(manifest.get('gatekeeper', {}), dict) else {}
        shopier = manifest.get('shopier', {}) if isinstance(manifest.get('shopier', {}), dict) else {}
        product_factory = manifest.get('product_factory', {}) if isinstance(manifest.get('product_factory', {}), dict) else {}
        revenue_optimizer = manifest.get('revenue_optimizer', {}) if isinstance(manifest.get('revenue_optimizer', {}), dict) else {}
        learning_loop = manifest.get('learning_loop', {}) if isinstance(manifest.get('learning_loop', {}), dict) else {}
        social_publish = manifest.get('social_publish', {}) if isinstance(manifest.get('social_publish', {}), dict) else {}
        community_closer = manifest.get('community_closer', {}) if isinstance(manifest.get('community_closer', {}), dict) else {}
        video_bundle = manifest.get('video_bundle', {}) if isinstance(manifest.get('video_bundle', {}), dict) else {}
        if not content.get('topic'):
            issues.append('manifest content topic missing')
        if gatekeeper.get('status') not in {'ready_to_publish', 'quarantine'}:
            issues.append('gatekeeper status missing')
        if gatekeeper.get('status') == 'ready_to_publish' and len(list(ready_dir.glob('*'))) == 0:
            warnings.append('ready_to_publish empty')
        if gatekeeper.get('status') == 'quarantine' and len(list(quarantine_dir.glob('*'))) == 0:
            warnings.append('quarantine empty')
        if len(product_factory.get('products', [])) == 0:
            issues.append('product_factory empty')
        if not shopier.get('primary_product', {}):
            issues.append('shopier primary product missing')
        if 'revenue_score' not in revenue_optimizer:
            issues.append('revenue optimizer score missing')
        if 'focus_shift' not in learning_loop:
            issues.append('learning loop focus missing')
        if not social_publish:
            warnings.append('social publish bundle missing or dry run only')
        if not community_closer:
            warnings.append('community closer bundle missing or dry run only')
        if not video_bundle:
            warnings.append('video bundle missing or fallback rendered')
    else:
        issues.append('manifest invalid')

    ok = len(issues) == 0
    recommendation = 'Pipeline saglikli ve cikti uretiyor.' if ok else 'Eksik artefactleri tamamla ve manifest semasini kontrol et.'
    return {
        'date': today,
        'ok': ok,
        'issues': issues,
        'warnings': warnings,
        'files': files,
        'publish_ready_dir': str(ready_dir),
        'quarantine_dir': str(quarantine_dir),
        'recommendation': recommendation,
    }



def main() -> None:
    parser = argparse.ArgumentParser(description='Write a daily healthcheck for pipeline outputs.')
    parser.add_argument('--date', default=datetime.date.today().isoformat(), help='Processing date in YYYY-MM-DD format.')
    args = parser.parse_args()

    result = healthcheck(args.date)
    out_dir = Path('output')
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f'healthcheck_{args.date}.json'
    md_path = out_dir / f'healthcheck_{args.date}.md'
    write_json(json_path, result)

    lines = [f'# Healthcheck ({args.date})\n', f"- ok: {result['ok']}"]
    lines.append(f"- ready_to_publish: {result['publish_ready_dir']}")
    lines.append(f"- quarantine: {result['quarantine_dir']}")
    if result.get('issues'):
        lines.append('## Issues')
        for issue in result['issues']:
            lines.append(f'- {issue}')
    if result.get('warnings'):
        lines.append('## Warnings')
        for warning in result['warnings']:
            lines.append(f'- {warning}')
    lines.append(f"\n- Recommendation: {result['recommendation']}")
    write_text(md_path, '\n'.join(lines))
    print(f'Healthcheck yazildi: {json_path}')


if __name__ == '__main__':
    main()
