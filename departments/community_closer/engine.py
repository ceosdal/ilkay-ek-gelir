from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from runtime import ensure_dir, normalize_whitespace, write_json, write_text

from .schemas import CommunityAction, CommunityItem


REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / 'output'
STATE_DIR = REPO_ROOT / 'state'
CLOSER_DIR = ensure_dir(OUTPUT_DIR / 'community_closer')


HOT_PATTERNS = [
    r'\bkit\b',
    r'\brehber\b',
    r'\bfiyat\b',
    r'\bkaç\b',
    r'\bnasıl alırım\b',
    r'\bnasıl alınır\b',
    r'\blink\b',
    r'\bsatın\b',
    r'\başvur\b',
    r'\bdetay\b',
    r'\bpdf\b',
]

COLLAB_PATTERNS = [r'\biş birliği\b', r'\bcollab\b', r'\bpartner\b', r'\bsponsor\b', r'\bortaklık\b']
QUESTION_PATTERNS = [r'\bnedir\b', r'\bnasıl\b', r'\bhow\b', r'\bwhat\b', r'\bnerede\b', r'\bhangi\b']
SPAM_PATTERNS = [r'https?://', r'\bcasino\b', r'\bcrypto\b', r'\bgamble\b', r'\bfree money\b', r'\bpuan kazan\b']


class CloserBundle(BaseModel):
    date: str
    actions: list[CommunityAction] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    warnings: list[str] = Field(default_factory=list)



def _normalize(text: str) -> str:
    return re.sub(r'\s+', ' ', normalize_whitespace(text)).strip().lower()



def classify_text(text: str) -> tuple[str, str]:
    normalized = _normalize(text)
    if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in SPAM_PATTERNS):
        return 'Spam', 'spam'
    if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in COLLAB_PATTERNS):
        return 'İş Birliği', 'collaboration'
    if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in HOT_PATTERNS):
        return 'Sıcak Satış', 'hot'
    if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in QUESTION_PATTERNS):
        return 'Soru', 'question'
    return 'Diğer', 'other'



def _extract_shopier_url(shopier: dict[str, Any]) -> str:
    if not isinstance(shopier, dict):
        return ''
    page = shopier.get('page', {}) if isinstance(shopier.get('page', {}), dict) else {}
    primary = shopier.get('primary_product', {}) if isinstance(shopier.get('primary_product', {}), dict) else {}
    return str(page.get('conversion_url') or primary.get('conversion_url') or primary.get('url') or '')



def _value_summary(shopier: dict[str, Any]) -> str:
    if not isinstance(shopier, dict):
        return ''
    page = shopier.get('page', {}) if isinstance(shopier.get('page', {}), dict) else {}
    summary = str(page.get('short_description') or page.get('description') or '').strip()
    if summary:
        return summary
    primary = shopier.get('primary_product', {}) if isinstance(shopier.get('primary_product', {}), dict) else {}
    return str(primary.get('short_description') or primary.get('sales_hook') or '').strip()



def build_comment_reply(item: CommunityItem | dict[str, Any], shopier: dict[str, Any]) -> CommunityAction:
    candidate = item.model_dump() if isinstance(item, CommunityItem) else dict(item)
    text = str(candidate.get('text', ''))
    category, keyword = classify_text(text)
    url = _extract_shopier_url(shopier)
    summary = _value_summary(shopier)
    if category == 'Sıcak Satış':
        reply = f'Tabii, detaylı rehber için {url}\n\n{summary or "Satılabilir dijital paket hazır."}'.strip()
        notes = ['hot lead detected', 'link attached']
    elif category == 'Soru':
        reply = f'Kısaca: {summary or "İlgili dijital paket burada."} Detaylar için {url}'.strip()
        notes = ['question answered']
    elif category == 'İş Birliği':
        reply = 'İş birliği için kısa bir özet ve hedefini yaz, uygun akışı paylaşayım.'
        notes = ['collaboration note']
    elif category == 'Spam':
        reply = ''
        notes = ['spam ignored']
    else:
        reply = f'Teşekkürler! İlgili paket ve detaylar için {url}'.strip() if url else 'Teşekkürler!'
        notes = ['default community reply']
    return CommunityAction(channel=str(candidate.get('channel', 'comment')), category=category, reply=reply, shopier_url=url, keyword=keyword, dry_run=True, notes=notes)



def build_inbox_reply(item: CommunityItem | dict[str, Any], shopier: dict[str, Any]) -> CommunityAction:
    candidate = item.model_dump() if isinstance(item, CommunityItem) else dict(item)
    text = str(candidate.get('text', ''))
    category, keyword = classify_text(text)
    url = _extract_shopier_url(shopier)
    summary = _value_summary(shopier)
    if category == 'Sıcak Satış':
        reply = f'Merhaba, tam aradığın paket burada: {url}\n\n{summary or "Detaylı dijital ürün hazır."}\n\nİstersen kısa özetini de gönderebilirim.'.strip()
        notes = ['closing reply prepared']
    elif category == 'Soru':
        reply = f'Elbette, bu ürün {summary or "pratik ve satılabilir dijital paket"} olarak hazır. Link: {url}'.strip()
        notes = ['FAQ reply prepared']
    elif category == 'İş Birliği':
        reply = 'İş birliği detaylarını ve hedefini paylaş, en uygun öneriyi netleştireyim.'
        notes = ['collab reply prepared']
    elif category == 'Spam':
        reply = ''
        notes = ['spam skipped']
    else:
        reply = f'Teşekkürler! Daha fazla bilgi için link: {url}'.strip() if url else 'Teşekkürler!'
        notes = ['generic inbox reply']
    return CommunityAction(channel=str(candidate.get('channel', 'inbox')), category=category, reply=reply, shopier_url=url, keyword=keyword, dry_run=True, notes=notes)



def build_closer_bundle(manifest: dict[str, Any], shopier: dict[str, Any], comments: list[CommunityItem | dict[str, Any]] | None = None, inbox: list[CommunityItem | dict[str, Any]] | None = None) -> CloserBundle:
    comments = comments or []
    inbox = inbox or []
    actions: list[CommunityAction] = []
    warnings: list[str] = []
    for item in comments:
        action = build_comment_reply(item, shopier)
        if action.reply:
            actions.append(action)
    for item in inbox:
        action = build_inbox_reply(item, shopier)
        if action.reply:
            actions.append(action)
    if not actions:
        warnings.append('No community items found; dry-run only')
    bundle = CloserBundle(date=str(manifest.get('date', datetime.now(timezone.utc).date().isoformat())), actions=actions, warnings=warnings)
    out_dir = ensure_dir(CLOSER_DIR)
    json_path = out_dir / f'community_closer_{bundle.date}.json'
    md_path = out_dir / f'community_closer_{bundle.date}.md'
    write_json(json_path, bundle.model_dump())
    lines = [
        f'# Community Closer ({bundle.date})',
        f'- actions: {len(bundle.actions)}',
    ]
    for action in bundle.actions:
        preview = action.reply[:180].replace('\n', ' ')
        lines.append(f'- {action.channel} / {action.category}: {preview}')
    if warnings:
        lines.append('## Warnings')
        for warning in warnings:
            lines.append(f'- {warning}')
    write_text(md_path, '\n'.join(lines) + '\n')
    return bundle
