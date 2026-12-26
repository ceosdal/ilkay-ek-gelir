from __future__ import annotations

import html
import os
import textwrap
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from pydantic import BaseModel, Field

from runtime import ensure_dir, normalize_whitespace, slugify, write_json, write_text


REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "output"
MEDIA_DIR = OUTPUT_DIR / "media_assets"


class MediaFrame(BaseModel):
    title: str
    subtitle: str = ""
    body: list[str] = Field(default_factory=list)
    footer: str = ""
    accent: str = "#111827"


class MediaBundle(BaseModel):
    slug: str
    title: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    cover_png: str = ""
    carousel_pngs: list[str] = Field(default_factory=list)
    story_png: str = ""
    square_png: str = ""
    pdf_path: str = ""
    html_path: str = ""
    manifest_path: str = ""
    frames: list[MediaFrame] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


DEFAULT_PALETTE = {
    "bg": "#0f172a",
    "surface": "#111827",
    "surface_2": "#1f2937",
    "text": "#f9fafb",
    "muted": "#cbd5e1",
    "accent": "#38bdf8",
    "accent_2": "#a78bfa",
    "border": "rgba(255,255,255,0.12)",
}


def _palette_from_voice(voice_pack: dict[str, Any] | None) -> dict[str, str]:
    palette = dict(DEFAULT_PALETTE)
    tone = ""
    if isinstance(voice_pack, dict):
        voice = voice_pack.get("voice", {}) if isinstance(voice_pack.get("voice", {}), dict) else {}
        tone = str(voice.get("tone", "")).lower()
    if any(key in tone for key in ["premium", "kurumsal"]):
        palette["accent"] = "#f59e0b"
        palette["accent_2"] = "#ec4899"
    if any(key in tone for key in ["samimi", "friendly"]):
        palette["accent"] = "#22c55e"
    if any(key in tone for key in ["net", "direct"]):
        palette["accent"] = "#38bdf8"
    return palette


def _safe_lines(text: str, width: int = 34, limit: int = 6) -> list[str]:
    wrapped = textwrap.wrap(normalize_whitespace(text), width=width)
    if len(wrapped) > limit:
        wrapped = wrapped[:limit]
        wrapped[-1] = wrapped[-1][: max(0, width - 1)] + "…"
    return wrapped or [""]


def _build_frames(candidate: dict[str, Any], product_page: dict[str, Any] | None = None) -> list[MediaFrame]:
    topic = str(candidate.get("title") or candidate.get("topic") or "İçerik Paketi")
    caption = normalize_whitespace(str(candidate.get("caption", "")))
    cta = normalize_whitespace(str(candidate.get("cta", "")))
    hook = normalize_whitespace(str((candidate.get("hooks") or [""])[0] if isinstance(candidate.get("hooks"), list) else ""))
    product_title = ""
    product_benefit = ""
    if isinstance(product_page, dict):
        product_title = normalize_whitespace(str(product_page.get("title", "")))
        product_benefit = normalize_whitespace(str(product_page.get("short_description", "")))

    slides = [
        MediaFrame(
            title=topic,
            subtitle=hook or "Günlük yüksek dönüşümlü içerik",
            body=_safe_lines(caption or "Tek fikir, net fayda, doğal yönlendirme.", 30, 5),
            footer=cta or "Profildeki linkten detay al",
            accent="#38bdf8",
        ),
        MediaFrame(
            title="Problem",
            subtitle="Kısa dikkat süresi",
            body=[
                "İlk 3 saniyede dikkat çek.",
                "Tek problem anlat.",
                "Tek çözüm göster.",
            ],
            footer="Gereksiz karmaşa yok",
            accent="#a78bfa",
        ),
        MediaFrame(
            title="Çözüm",
            subtitle="Organik ve güvenli büyüme",
            body=[
                "Marka sesiyle uyumlu.",
                "Sosyal platformlara uyarlanmış.",
                "Yayınlanabilir paket.",
            ],
            footer="Editör notu: kısa, net, premium",
            accent="#22c55e",
        ),
    ]

    if product_title or product_benefit:
        slides.append(
            MediaFrame(
                title=product_title or "Shopier Ürünü",
                subtitle="Satılabilir dijital paket",
                body=_safe_lines(product_benefit or "PDF / şablon / mini audit paketi", 31, 4),
                footer="Yorumlara KİT yaz",
                accent="#f59e0b",
            )
        )

    slides.extend(
        [
            MediaFrame(
                title="CTA",
                subtitle="Doğal soft-sell",
                body=[
                    "Profildeki linki kontrol et.",
                    "Detaylı rehber için KİT yaz.",
                    "İnsan gibi, kısa ve net.",
                ],
                footer="Sert satış yok, doğal yönlendirme var",
                accent="#ec4899",
            ),
            MediaFrame(
                title="Güven",
                subtitle="Tutarlı yayın stili",
                body=[
                    "Aynı ton",
                    "Aynı kalite",
                    "Aynı netlik",
                ],
                footer="Her slayt aynı marka dilinde",
                accent="#38bdf8",
            ),
            MediaFrame(
                title="Kapanış",
                subtitle="Hazır varlık paketi",
                body=[
                    "PNG carousel",
                    "Kapak görseli",
                    "PDF marka kiti",
                ],
                footer="Production-ready render",
                accent="#a78bfa",
            ),
        ]
    )
    return slides[:7]


def _font_stack() -> str:
    return 'Inter, Arial, Helvetica, sans-serif'



def _escape_lines(lines: Iterable[str]) -> str:
    return "".join(f"<li>{html.escape(line)}</li>" for line in lines if line)



def _render_html(frame: MediaFrame, palette: dict[str, str], width: int, height: int) -> str:
    body_html = "".join(f"<li>{html.escape(line)}</li>" for line in frame.body if line)
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
    :root {{
        --bg: {palette['bg']};
        --surface: {palette['surface']};
        --surface-2: {palette['surface_2']};
        --text: {palette['text']};
        --muted: {palette['muted']};
        --accent: {palette['accent']};
        --accent-2: {palette['accent_2']};
        --border: {palette['border']};
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ width: 100%; height: 100%; margin: 0; padding: 0; background: var(--bg); font-family: {_font_stack()}; }}
    body {{
        width: {width}px;
        height: {height}px;
        display: flex;
        align-items: center;
        justify-content: center;
        background:
            radial-gradient(circle at 20% 20%, rgba(56,189,248,0.22), transparent 24%),
            radial-gradient(circle at 80% 10%, rgba(167,139,250,0.18), transparent 20%),
            linear-gradient(145deg, #0f172a, #111827 55%, #0b1220);
        color: var(--text);
    }}
    .frame {{
        width: 94%;
        height: 94%;
        border-radius: 36px;
        background: linear-gradient(180deg, rgba(17,24,39,0.92), rgba(15,23,42,0.94));
        border: 1px solid var(--border);
        box-shadow: 0 24px 80px rgba(0,0,0,0.4);
        padding: 56px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        overflow: hidden;
    }}
    .badge {{
        display: inline-flex;
        align-items: center;
        gap: 10px;
        font-size: 18px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
    }}
    .dot {{
        width: 12px; height: 12px; border-radius: 999px; background: linear-gradient(135deg, var(--accent), var(--accent-2));
        box-shadow: 0 0 18px rgba(56,189,248,0.6);
    }}
    h1 {{ margin: 18px 0 0; font-size: 64px; line-height: 1.02; letter-spacing: -0.05em; }}
    h2 {{ margin: 10px 0 0; font-size: 28px; line-height: 1.2; color: var(--muted); font-weight: 500; }}
    ul {{ margin: 0; padding-left: 24px; font-size: 30px; line-height: 1.28; color: var(--text); }}
    li {{ margin: 10px 0; }}
    .footer {{
        display: flex;
        justify-content: space-between;
        align-items: end;
        gap: 24px;
        margin-top: 18px;
        color: var(--muted);
        font-size: 24px;
    }}
    .pill {{
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 12px 18px;
        border-radius: 999px;
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.08);
    }}
    .box {{
        margin-top: 20px;
        padding: 26px 28px;
        border-radius: 24px;
        background: linear-gradient(180deg, rgba(255,255,255,0.05), rgba(255,255,255,0.03));
        border: 1px solid rgba(255,255,255,0.08);
    }}
</style>
</head>
<body>
  <main class="frame">
    <div>
      <div class="badge"><span class="dot"></span><span>{html.escape(frame.subtitle or 'Media Factory')}</span></div>
      <h1>{html.escape(frame.title)}</h1>
      <div class="box">
        <ul>{body_html}</ul>
      </div>
    </div>
    <div class="footer">
      <div class="pill">{html.escape(frame.footer or 'Ready to publish')}</div>
      <div class="pill">{width}×{height}</div>
    </div>
  </main>
</body>
</html>"""



def _try_render_playwright(html_content: str, out_path: Path, width: int, height: int) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
            page.set_content(html_content, wait_until="networkidle")
            page.screenshot(path=str(out_path), full_page=True, type="png")
            browser.close()
            return True
    except Exception:
        return False



def _render_png_fallback(frame: MediaFrame, out_path: Path, width: int, height: int, palette: dict[str, str]) -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (width, height), palette["bg"])
    draw = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", max(24, width // 18))
        subtitle_font = ImageFont.truetype("DejaVuSans.ttf", max(18, width // 34))
        body_font = ImageFont.truetype("DejaVuSans.ttf", max(18, width // 40))
        footer_font = ImageFont.truetype("DejaVuSans.ttf", max(16, width // 44))
    except Exception:
        title_font = subtitle_font = body_font = footer_font = ImageFont.load_default()

    # Background accents
    draw.rounded_rectangle((24, 24, width - 24, height - 24), radius=32, outline=palette["border"], width=3)
    draw.ellipse((int(width * 0.72), 40, width - 20, int(height * 0.32)), fill=palette["accent_2"])
    draw.ellipse((10, int(height * 0.62), int(width * 0.28), height - 10), fill=palette["accent"])

    x = int(width * 0.08)
    y = int(height * 0.12)
    draw.text((x, y), frame.subtitle.upper()[:24], fill=palette["muted"], font=subtitle_font)
    y += int(height * 0.08)
    draw.text((x, y), frame.title, fill=palette["text"], font=title_font)
    y += int(height * 0.16)
    for line in frame.body:
        draw.text((x, y), f"• {line}", fill=palette["text"], font=body_font)
        y += int(height * 0.07)

    footer_y = height - int(height * 0.14)
    draw.rounded_rectangle((x, footer_y, width - x, footer_y + int(height * 0.08)), radius=18, fill=palette["surface_2"])
    draw.text((x + 20, footer_y + 16), frame.footer[:60], fill=palette["muted"], font=footer_font)
    img.save(out_path)



def render_png_card(frame: MediaFrame, out_path: Path, size: tuple[int, int], voice_pack: dict[str, Any] | None = None) -> Path:
    width, height = size
    palette = _palette_from_voice(voice_pack)
    html_content = _render_html(frame, palette, width, height)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not _try_render_playwright(html_content, out_path, width, height):
        _render_png_fallback(frame, out_path, width, height, palette)
    return out_path



def build_pdf_kit(html_sections: list[dict[str, Any]], out_path: Path, title: str, voice_pack: dict[str, Any] | None = None) -> Path:
    palette = _palette_from_voice(voice_pack)
    styles = f"""
    @page {{ size: A4; margin: 18mm; }}
    body {{ font-family: {_font_stack()}; color: {palette['text']}; background: {palette['bg']}; }}
    h1, h2, h3 {{ color: {palette['text']}; }}
    .section {{ margin: 0 0 18px 0; padding: 16px 18px; border-radius: 18px; background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); }}
    .tag {{ display: inline-block; margin-right: 8px; padding: 4px 10px; border-radius: 999px; background: {palette['accent']}; color: #0f172a; font-size: 11px; font-weight: 700; }}
    .muted {{ color: {palette['muted']}; }}
    ul {{ margin: 8px 0 0 18px; }}
    """
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        f"<title>{html.escape(title)}</title>",
        f"<style>{styles}</style></head><body>",
        f"<h1>{html.escape(title)}</h1>",
    ]
    for section in html_sections:
        heading = html.escape(str(section.get("heading", "Section")))
        subtitle = html.escape(str(section.get("subtitle", "")))
        bullets = section.get("bullets", []) if isinstance(section.get("bullets", []), list) else []
        paragraph = html.escape(str(section.get("paragraph", "")))
        parts.append("<div class='section'>")
        parts.append(f"<h2>{heading}</h2>")
        if subtitle:
            parts.append(f"<p class='muted'>{subtitle}</p>")
        if paragraph:
            parts.append(f"<p>{paragraph}</p>")
        if bullets:
            parts.append("<ul>")
            for item in bullets:
                parts.append(f"<li>{html.escape(str(item))}</li>")
            parts.append("</ul>")
        parts.append("</div>")
    parts.append("</body></html>")
    html_doc = "".join(parts)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from weasyprint import HTML

        HTML(string=html_doc).write_pdf(str(out_path))
    except Exception as exc:
        fallback_html = out_path.with_suffix('.html')
        fallback_html.write_text(html_doc + f"\n<!-- PDF fallback because: {exc} -->\n", encoding='utf-8')
        raise RuntimeError(f"WeasyPrint render failed: {exc}") from exc
    return out_path



def render_carousel_bundle(
    candidate: dict[str, Any],
    voice_pack: dict[str, Any] | None,
    product_page: dict[str, Any] | None,
    out_dir: Path,
    prefix: str | None = None,
) -> list[Path]:
    out_dir = ensure_dir(out_dir)
    slug = prefix or slugify(str(candidate.get("title") or candidate.get("topic") or "content"))
    frames = _build_frames(candidate, product_page)
    outputs: list[Path] = []
    for idx, frame in enumerate(frames, start=1):
        file_path = out_dir / f"{slug}_slide_{idx:02d}.png"
        render_png_card(frame, file_path, (1080, 1350), voice_pack=voice_pack)
        outputs.append(file_path)
    return outputs



def build_media_bundle(
    candidate: dict[str, Any],
    voice_pack: dict[str, Any] | None,
    product_page: dict[str, Any] | None = None,
    out_dir: Path | None = None,
) -> MediaBundle:
    out_dir = ensure_dir(out_dir or (MEDIA_DIR / datetime.now(timezone.utc).date().isoformat()))
    slug = slugify(str(candidate.get("id") or candidate.get("title") or candidate.get("topic") or "content"))
    frames = _build_frames(candidate, product_page)

    cover = render_png_card(frames[0], out_dir / f"{slug}_cover_1080x1080.png", (1080, 1080), voice_pack=voice_pack)
    story = render_png_card(frames[0], out_dir / f"{slug}_story_1080x1920.png", (1080, 1920), voice_pack=voice_pack)
    square = render_png_card(frames[0], out_dir / f"{slug}_square_1080x1080.png", (1080, 1080), voice_pack=voice_pack)
    carousel = render_carousel_bundle(candidate, voice_pack, product_page, out_dir / "carousel", prefix=slug)

    pdf_sections: list[dict[str, Any]] = [
        {
            "heading": "Özet",
            "subtitle": str(candidate.get("title", "")),
            "paragraph": normalize_whitespace(str(candidate.get("caption", ""))),
            "bullets": [str(item) for item in candidate.get("hashtags", []) if str(item).strip()],
        },
        {
            "heading": "Soft Sell",
            "subtitle": "Doğal yönlendirme",
            "paragraph": normalize_whitespace(str((product_page or {}).get("short_description", ""))),
            "bullets": [str(item) for item in ((product_page or {}).get("includes", []) if isinstance((product_page or {}).get("includes", []), list) else [])],
        },
    ]
    pdf_path = out_dir / f"{slug}_brand_kit.pdf"
    build_pdf_kit(pdf_sections, pdf_path, title=f"{candidate.get('title', 'Brand Kit')}", voice_pack=voice_pack)

    manifest = {
        "slug": slug,
        "title": candidate.get("title", ""),
        "cover_png": str(cover),
        "story_png": str(story),
        "square_png": str(square),
        "carousel_pngs": [str(item) for item in carousel],
        "pdf_path": str(pdf_path),
        "frames": [frame.model_dump() for frame in frames],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path = out_dir / f"{slug}_media_manifest.json"
    write_json(manifest_path, manifest)

    bundle = MediaBundle(
        slug=slug,
        title=str(candidate.get("title", "")),
        cover_png=str(cover),
        carousel_pngs=[str(item) for item in carousel],
        story_png=str(story),
        square_png=str(square),
        pdf_path=str(pdf_path),
        html_path=str(pdf_path.with_suffix('.html')) if pdf_path.with_suffix('.html').exists() else "",
        manifest_path=str(manifest_path),
        frames=frames,
        notes=["Playwright render used when available; Pillow fallback otherwise."] if not _try_render_playwright else [],
    )
    return bundle



def render_carousel_bundle_only(candidate: dict[str, Any], voice_pack: dict[str, Any] | None, product_page: dict[str, Any] | None, out_dir: Path, prefix: str | None = None) -> list[Path]:
    return render_carousel_bundle(candidate, voice_pack, product_page, out_dir, prefix=prefix)
