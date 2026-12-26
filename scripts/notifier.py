from __future__ import annotations

import argparse
import datetime
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from runtime import read_json, write_text



def _load_manifest(today: str) -> dict[str, Any]:
    manifest = read_json(Path('output') / f'manifest_{today}.json', {})
    return manifest if isinstance(manifest, dict) else {}



def build_message(manifest: dict[str, Any]) -> str:
    date = str(manifest.get('date', datetime.date.today().isoformat()))
    topic = str(manifest.get('content', {}).get('topic', 'yok'))
    focus = str(manifest.get('focus_plan', {}).get('top_topic', topic))
    content_score = manifest.get('content_quality', {}).get('score', 0)
    review_score = manifest.get('content_review', {}).get('score', 0)
    lead_count = manifest.get('outreach', {}).get('count', 0)
    deal_count = manifest.get('deals', {}).get('count', 0)
    revenue_score = manifest.get('revenue_optimizer', {}).get('revenue_score', 0)
    product_name = manifest.get('shopier', {}).get('primary_product', {}).get('name', manifest.get('product_factory', {}).get('primary_product', {}).get('name', 'yok'))
    campaign_days = len(manifest.get('campaign_plan', {}).get('campaign', [])) if isinstance(manifest.get('campaign_plan', {}).get('campaign', []), list) else 0
    strategy_score = manifest.get('strategy_report', {}).get('score', 0)
    learning_shift = manifest.get('learning_loop', {}).get('focus_shift', 'yok')
    health_ok = bool(manifest.get('healthcheck', {}).get('ok', False))
    health_status = 'OK' if health_ok else 'ISSUE'
    gatekeeper = manifest.get('gatekeeper', {}) if isinstance(manifest.get('gatekeeper', {}), dict) else {}
    gate_status = str(gatekeeper.get('status', 'unknown'))
    ready_count = int(gatekeeper.get('ready_to_publish', 0) or 0)
    quarantine_count = int(gatekeeper.get('quarantine', 0) or 0)
    next_action = str(manifest.get('next_best_action', ''))
    shopier_url = str(manifest.get('shopier', {}).get('primary_product', {}).get('conversion_url', ''))
    video_status = str(manifest.get('video_bundle', {}).get('status', 'unknown'))
    social_count = len(manifest.get('social_publish', {}).get('results', [])) if isinstance(manifest.get('social_publish', {}).get('results', []), list) else 0
    community_count = len(manifest.get('community_closer', {}).get('actions', [])) if isinstance(manifest.get('community_closer', {}).get('actions', []), list) else 0

    lines = [
        f'Günlük özet | {date}',
        f'Konu: {topic}',
        f'Odak: {focus}',
        f'Kalite: {content_score} | Review: {review_score} | Strategy: {strategy_score}',
        f'Revenue: {revenue_score} | Product: {product_name}',
        f'Lead: {lead_count} | Fırsat: {deal_count}',
        f'Gatekeeper: {gate_status} | Ready: {ready_count} | Quarantine: {quarantine_count}',
        f'Video: {video_status} | Social: {social_count} | Community: {community_count}',
        f'Healthcheck: {health_status}',
        f'Campaign: {campaign_days} gün | Learning: {learning_shift}',
        f'Öncelik: {next_action}',
    ]
    if shopier_url:
        lines.append(f'Shopier: {shopier_url}')
    return '\n'.join(lines)



def send_telegram(message: str, token: str, chat_id: str) -> bool:
    payload = urllib.parse.urlencode(
        {
            'chat_id': chat_id,
            'text': message,
            'disable_web_page_preview': 'true',
        }
    ).encode('utf-8')
    req = urllib.request.Request(
        f'https://api.telegram.org/bot{token}/sendMessage',
        data=payload,
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return 200 <= getattr(response, 'status', 200) < 300



def main() -> None:
    parser = argparse.ArgumentParser(description='Send a compact delivery summary.')
    parser.add_argument('--date', default=datetime.date.today().isoformat(), help='Processing date in YYYY-MM-DD format.')
    args = parser.parse_args()

    manifest = _load_manifest(args.date)
    message = build_message(manifest)

    out_dir = Path('output')
    out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = out_dir / f'notify_{args.date}.txt'
    md_path = out_dir / f'notify_{args.date}.md'
    txt_path.write_text(message, encoding='utf-8')
    write_text(md_path, '# Notify\n\n' + message.replace('\n', '\n\n') + '\n')

    token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    chat_id = os.getenv('TELEGRAM_CHAT_ID', '').strip()
    if not token or not chat_id:
        print(f'[skip] Telegram secret eksik. Yerel özet yazildi: {txt_path}')
        return

    try:
        ok = send_telegram(message, token, chat_id)
        print(f'[ok] Telegram gönderildi: {ok}')
    except Exception as exc:
        fallback = out_dir / f'notify_{args.date}_error.txt'
        fallback.write_text(str(exc), encoding='utf-8')
        print(f'[warn] Telegram gönderilemedi: {exc}')


if __name__ == '__main__':
    main()
