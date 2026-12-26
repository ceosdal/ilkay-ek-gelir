from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from runtime import ensure_dir, normalize_whitespace, read_json, slugify, write_json, write_text

from .schemas import ShopierCatalog, ShopierProduct


REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / 'data'
OUTPUT_DIR = REPO_ROOT / 'output'
PRODUCTS_DIR = DATA_DIR / 'shopier_products'
CATALOG_PATH = DATA_DIR / 'shopier_catalog.json'
OUTPUT_CATALOG_PATH = OUTPUT_DIR / 'shopier_catalog.json'


CATEGORY_MAP = {
    'shopify': 'e_commerce',
    'e-ticaret': 'e_commerce',
    'lead': 'lead_magnet',
    'brand': 'brand_kit',
    'prompt': 'prompt_pack',
    'content': 'content_system',
    'marketing': 'marketing_kit',
    'sales': 'sales_kit',
}

DEFAULT_FAQ = [
    {'q': 'Kimler için?', 'a': 'Sıfırdan organik büyüme ve hızlı dijital ürün satışı hedefleyenler için.'},
    {'q': 'Nasıl teslim edilir?', 'a': 'Dijital dosyalar anında indirilebilir paket halinde hazırlanır.'},
    {'q': 'İade var mı?', 'a': 'Dijital ürünlerde teslimat sonrası koşullar ürüne göre açıklanır.'},
]



def _package_path(name: str, fallback: Path) -> Path:
    pkg = sys.modules.get('departments.shopier_commerce')
    if pkg is not None and hasattr(pkg, name):
        return Path(getattr(pkg, name))
    return Path(fallback)



def _brand_safe(text: str) -> str:
    return normalize_whitespace(text)



def _topic(payload: dict[str, Any]) -> str:
    for key in ['topic', 'title', 'theme', 'primary_topic']:
        value = normalize_whitespace(str(payload.get(key, '')))
        if value:
            return value
    return 'Dijital ürün'



def _audience(payload: dict[str, Any]) -> str:
    candidates = [
        payload.get('target_audience'),
        payload.get('sector'),
        payload.get('focus_sector'),
        payload.get('top_sector'),
    ]
    for item in candidates:
        value = normalize_whitespace(str(item or ''))
        if value:
            return value
    return 'Küçük işletmeler'



def _category(topic: str) -> str:
    lower = topic.lower()
    for key, category in CATEGORY_MAP.items():
        if key in lower:
            return category
    return 'digital_product'



def _keyword(topic: str) -> str:
    base = slugify(topic).replace('-', '')
    return base[:18].upper() or 'KIT'



def _price_for_category(category: str) -> int:
    prices = {
        'brand_kit': 690,
        'e_commerce': 990,
        'lead_magnet': 390,
        'prompt_pack': 290,
        'content_system': 490,
        'marketing_kit': 590,
        'sales_kit': 790,
        'digital_product': 490,
    }
    return prices.get(category, 490)



def load_catalog(path: Path | None = None) -> ShopierCatalog:
    catalog_path = Path(path) if path is not None else _package_path('CATALOG_PATH', CATALOG_PATH)
    data = read_json(catalog_path, None)
    if isinstance(data, dict) and data.get('products'):
        try:
            return ShopierCatalog.model_validate(data)
        except Exception:
            pass
    return ShopierCatalog(products=[], notes=['catalog initialized'])



def save_catalog(catalog: ShopierCatalog, path: Path | None = None) -> Path:
    catalog_path = Path(path) if path is not None else _package_path('CATALOG_PATH', CATALOG_PATH)
    output_catalog_path = _package_path('OUTPUT_CATALOG_PATH', OUTPUT_CATALOG_PATH)
    ensure_dir(catalog_path.parent)
    write_json(catalog_path, catalog.model_dump())
    ensure_dir(output_catalog_path.parent)
    write_json(output_catalog_path, catalog.model_dump())
    return catalog_path



def build_product_offer(
    content: dict[str, Any],
    voice_pack: dict[str, Any] | None,
    review_pack: dict[str, Any] | None,
    media_bundle: Any | None,
    index: int = 1,
) -> ShopierProduct:
    topic = _topic(content)
    category = _category(topic)
    audience = _audience(content)
    keyword = _keyword(topic)
    price = _price_for_category(category)

    short_description = normalize_whitespace(
        str(
            content.get('caption')
            or f'{topic} için hızlı ve güven veren dijital paket.'
        )
    )
    long_description = (
        f'{topic} etrafında hazırlanmış, {audience} için tasarlanmış dijital ürün paketi. '
        'İçerik, görünüm ve satış dili tek yerde toplanır.'
    )
    tone = 'güven veren, net'
    if isinstance(voice_pack, dict):
        tone = normalize_whitespace(str(voice_pack.get('voice', {}).get('tone', tone))) or tone
    review_score = int((review_pack or {}).get('score', 0) or 0)

    includes = [
        'PDF dijital ürün',
        'PNG kapak ve carousel',
        'Satış metni',
        'Yorum tetikleyici soft-sell',
        f'Marka tonu: {tone}',
    ]
    if review_score:
        includes.append(f'Kalite skoru: {review_score}')

    bundle_paths: list[str] = []
    if media_bundle is not None:
        for attr in ['cover_png', 'story_png', 'square_png', 'pdf_path']:
            value = getattr(media_bundle, attr, '')
            if value:
                bundle_paths.append(str(value))
        bundle_paths.extend([str(item) for item in getattr(media_bundle, 'carousel_pngs', []) if item])
        includes.append(f'Görsel paket: {len(bundle_paths)} varlık')

    page_title = f'{topic} | {audience} için hazır dijital paket'
    page_subtitle = '0 bütçeyle üret, organik olarak sat'
    page_cta = 'Hemen indir ve kullan'

    faq = DEFAULT_FAQ + [
        {'q': 'Ne içeriyor?', 'a': ', '.join(includes[:4])},
        {'q': 'Neden şimdi?', 'a': 'Organik içerik + dijital ürün kombinasyonu hızlı test edilebilir.'},
    ]

    page_url = os.getenv('SHOPIER_BASE_URL', '').strip()
    conversion_url = ''
    if page_url:
        conversion_url = f'{page_url.rstrip("/")}/{slugify(topic)}'

    product = ShopierProduct(
        id=f'shopier-{slugify(topic)}-{index}',
        name=f'{topic} Dijital Paket',
        slug=slugify(topic),
        category=category,
        price_tl=price,
        target_audience=audience,
        pain_point=f'{audience} için düzenli içerik ve satış paketi kurmak zor olabilir.',
        short_description=short_description,
        long_description=long_description,
        includes=includes,
        faq=faq,
        conversion_url=conversion_url,
        conversion_keyword=keyword,
        soft_sell_hint=f'Yorumlara {keyword} yaz',
        page_title=page_title,
        page_subtitle=page_subtitle,
        page_cta=page_cta,
        bundle_paths=bundle_paths,
        performance={'content_index': index, 'review_score': review_score},
    )
    return product



def build_product_page_copy(product: ShopierProduct, content: dict[str, Any], voice_pack: dict[str, Any] | None = None) -> dict[str, Any]:
    tone = 'güven veren'
    if isinstance(voice_pack, dict):
        tone = normalize_whitespace(str(voice_pack.get('voice', {}).get('tone', tone))) or tone

    pain = product.pain_point or f'{product.target_audience} için zaman ve kalite arasında denge kurmak zor olabilir.'
    benefits = [
        f'{product.name} ile {product.target_audience} için hızlı kurulum',
        '0 bütçede test edilebilir yapı',
        f'{tone} satış dili',
        'Sosyal içerikten Shopier satışına köprü',
    ]
    launch_copy = (
        f'{product.page_title}. {pain} '
        f'{product.short_description}'
    )
    return {
        'title': product.page_title,
        'subtitle': product.page_subtitle,
        'short_description': product.short_description,
        'long_description': product.long_description,
        'benefits': benefits,
        'includes': product.includes,
        'faq': product.faq,
        'cta': product.page_cta,
        'launch_copy': launch_copy,
        'social_caption': f'{product.name} hazırlandı. {product.soft_sell_hint}. {product.page_cta}.',
        'conversion_url': product.conversion_url,
        'keyword_trigger': product.conversion_keyword,
        'tone': tone,
        'content_topic': _topic(content),
    }



def attach_soft_sell_bridge(content_index: int, product: ShopierProduct, caption: str = '') -> dict[str, Any] | None:
    if content_index % 4 != 0:
        return None
    trigger = product.conversion_keyword
    if not trigger:
        trigger = _keyword(product.slug or product.name)
    return {
        'enabled': True,
        'content_index': content_index,
        'keyword_trigger': trigger,
        'comment_reply': f'{trigger} yazanlara ürün linki ve kısa özet gönder.',
        'story_bridge': f'Bu içerik, {product.name} ile doğal olarak bağlantılıdır.',
        'caption_snippet': caption[:180],
        'product_id': product.id,
        'conversion_url': product.conversion_url,
    }



def _upsert_product(catalog: ShopierCatalog, product: ShopierProduct) -> ShopierCatalog:
    products = [item for item in catalog.products if item.slug != product.slug]
    products.append(product)
    products.sort(key=lambda item: item.created_at)
    catalog.products = products
    return catalog



def sync_catalog(
    content: dict[str, Any],
    voice_pack: dict[str, Any] | None,
    review_pack: dict[str, Any] | None,
    media_bundle: Any | None,
    index: int = 1,
    path: Path | None = None,
) -> dict[str, Any]:
    catalog = load_catalog(path)
    product = build_product_offer(content, voice_pack, review_pack, media_bundle, index=index)
    catalog = _upsert_product(catalog, product)
    save_catalog(catalog, path)
    page = build_product_page_copy(product, content, voice_pack)
    products_dir = _package_path('PRODUCTS_DIR', PRODUCTS_DIR)
    bundle_dir = ensure_dir(products_dir / product.slug)
    write_json(bundle_dir / 'product.json', product.model_dump())
    write_json(bundle_dir / 'page.json', page)
    write_text(bundle_dir / 'page.md', _page_markdown(product, page))
    write_text(bundle_dir / 'launch_copy.txt', page['launch_copy'])
    return {
        'catalog': catalog.model_dump(),
        'primary_product': product.model_dump(),
        'page': page,
        'bundle_dir': str(bundle_dir),
    }



def _page_markdown(product: ShopierProduct, page: dict[str, Any]) -> str:
    lines = [
        f"# {page['title']}",
        '',
        page['subtitle'],
        '',
        page['short_description'],
        '',
        '## Neler dahil',
    ]
    lines.extend(f'- {item}' for item in page.get('includes', []))
    lines.extend(['', '## SSS'])
    for faq in page.get('faq', []):
        if isinstance(faq, dict):
            lines.append(f"- {faq.get('q', '')}: {faq.get('a', '')}")
    lines.extend([
        '',
        f"## CTA: {page['cta']}",
        '',
        f'Soft sell trigger: {product.soft_sell_hint}',
    ])
    return '\n'.join(lines).strip() + '\n'
