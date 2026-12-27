from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

COVERS_DIR = Path("output/shopier_covers")
REELS_DIR = Path("output/shopier_reels")
COVERS_DIR.mkdir(parents=True, exist_ok=True)
REELS_DIR.mkdir(parents=True, exist_ok=True)

PRODUCTS = [
    {
        "slug": "sosyal-medya",
        "tag": "YILDIZ DİJİTAL STÜDYO",
        "title": "7/24 Sosyal Medya Otomasyonu",
        "subtitle": "30 Günlük Hazır Takvim + Otomatik İçerik Akışı",
        "bullets": [
            "Sektör bazlı hazır kanca ve paylaşım metinleri",
            "Anında dijital teslimat ve hızlı kurulum",
            "Teknik bilgi gerektirmeyen Türkçe rehber",
        ],
        "price": "499 TL",
        "accent": (124, 58, 237),
        "hook": "Her gün 'Bugün ne paylaşacağım?' derdine son!",
        "pain": "Düzensiz paylaşım yapan işletmeler her gün potansiyel müşteriyi rakiplerine bırakıyor.",
    },
    {
        "slug": "whatsapp-dm",
        "tag": "YILDIZ DİJİTAL STÜDYO",
        "title": "WhatsApp & DM Satış Otomasyonu",
        "subtitle": "7/24 Otomatik Karşılama + Sipariş Takip Akışı",
        "bullets": [
            "Gece gelen 'Fiyat nedir?' mesajına anında yanıt",
            "Sıcak müşteriyi siparişe yönlendiren şablonlar",
            "Adım adım Türkçe kurulum ve takip desteği",
        ],
        "price": "699 TL",
        "accent": (16, 185, 129),
        "hook": "Gece 23:00'te yazan müşteriyi sabaha kadar bekletmeyin.",
        "pain": "Geç dönülen her fiyat sorusu çoğu zaman başka işletmede siparişe dönüşüyor.",
    },
    {
        "slug": "raporlama-teklif",
        "tag": "YILDIZ DİJİTAL STÜDYO",
        "title": "Excel & PDF Raporlama Sistemi",
        "subtitle": "Tek Tıkla Teklif + Kâr-Zarar Takibi",
        "bullets": [
            "Anında Dijital Teslimat",
            "Adım Adım Türkçe Kurulum Rehberi",
            "Kurulum Desteği ve Shopier Güvencesi",
        ],
        "price": "899 TL",
        "accent": (99, 102, 241),
        "hook": "Saatlerce Excel doldurup tek tek PDF hazırlamaya son!",
        "pain": "Manuel teklif ve gelir-gider takibi her hafta saatler çalar ve hata riskini büyütür.",
    },
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            test = f"{cur} {w}"
            if draw.textbbox((0, 0), test, font=font)[2] <= max_width:
                cur = test
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_check_item(d: ImageDraw.ImageDraw, x: int, y: int, size: int, acc: tuple[int, int, int]) -> None:
    d.ellipse([x, y, x + size, y + size], fill=acc)
    p1 = (x + int(size * 0.24), y + int(size * 0.53))
    p2 = (x + int(size * 0.43), y + int(size * 0.72))
    p3 = (x + int(size * 0.76), y + int(size * 0.31))
    w = max(3, size // 8)
    d.line([p1, p2], fill=(255, 255, 255), width=w)
    d.line([p2, p3], fill=(255, 255, 255), width=w)


def draw_cover(p: dict) -> Path:
    img = Image.new("RGB", (1080, 1080), (11, 17, 32))
    d = ImageDraw.Draw(img)
    acc = p["accent"]

    d.rounded_rectangle([48, 48, 1032, 1032], radius=40, fill=(22, 31, 53), outline=acc, width=4)
    # Ust marka rozeti
    f_tag = load_font(24, bold=True)
    tag_w = d.textbbox((0, 0), p["tag"], font=f_tag)[2]
    d.rounded_rectangle([108, 108, 108 + tag_w + 48, 162], radius=24, fill=(32, 44, 72))
    d.text((132, 119), p["tag"], fill=(226, 232, 240), font=f_tag)

    # Baslik & alt baslik
    f_title = load_font(62, bold=True)
    y = 205
    for line in wrap_text(d, p["title"], f_title, 864):
        d.text((108, y), line, fill=(255, 255, 255), font=f_title)
        y += 76

    f_sub = load_font(31)
    y += 16
    for line in wrap_text(d, p["subtitle"], f_sub, 864):
        d.text((108, y), line, fill=(203, 213, 225), font=f_sub)
        y += 44

    div_y = max(465, y + 26)
    d.line([(108, div_y), (972, div_y)], fill=(51, 65, 85), width=2)

    # Maddeler (vektor onay ikonlu)
    f_bul = load_font(32)
    by = div_y + 42
    for b in p["bullets"]:
        draw_check_item(d, 108, by + 4, 34, acc)
        for idx_l, bl in enumerate(wrap_text(d, b, f_bul, 804)):
            d.text((160, by), bl, fill=(241, 245, 249), font=f_bul)
            by += 44
        by += 26

    # Alt fiyat + guven bandi
    d.rounded_rectangle([108, 825, 430, 935], radius=24, fill=acc)
    f_price = load_font(50, bold=True)
    pw = d.textbbox((0, 0), p["price"], font=f_price)[2]
    d.text((108 + (322 - pw) // 2, 848), p["price"], fill=(255, 255, 255), font=f_price)

    d.text((472, 842), "SHOPIER GÜVENCESİYLE", fill=(226, 232, 240), font=load_font(28, bold=True))
    d.text((472, 886), "Tek seferlik ödeme • Anında teslimat", fill=(148, 163, 184), font=load_font(24))

    out = COVERS_DIR / f"{p['slug']}.png"
    img.save(out, "PNG")
    return out


def build_reel_video(p: dict) -> Path | None:
    if not shutil.which("ffmpeg"):
        print("UYARI: ffmpeg bulunamadı, video üretimi atlandı.")
        return None

    acc = p["accent"]
    slides = [
        ("SORUN", p["hook"], "Çözümü 10 saniyede görün", False),
        ("NEDEN ÖNEMLİ?", p["pain"], p["title"], False),
        (p["title"], "", p["subtitle"], True),
        ("ANINDA DİJİTAL TESLİMAT", f"{p['price']}\nShopier Güvencesiyle", "Satın alma linki ilk yorumda", False),
    ]
    tmp_files: list[Path] = []
    out_mp4 = REELS_DIR / f"{p['slug']}.mp4"
    try:
        for idx, (top, mid, bot, is_bullets) in enumerate(slides, 1):
            img = Image.new("RGB", (1080, 1920), (11, 17, 32))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([58, 170, 1022, 1750], radius=50, fill=(22, 31, 53), outline=acc, width=5)

            # Ust etiket & ilerleme cubugu
            d.text((118, 250), p["tag"], fill=(148, 163, 184), font=load_font(28, bold=True))
            for step in range(4):
                sx = 118 + step * 214
                d.rounded_rectangle(
                    [sx, 315, sx + 198, 329],
                    radius=7,
                    fill=acc if step < idx else (51, 65, 85),
                )

            f_sec = load_font(38, bold=True)
            y = 430
            for line in wrap_text(d, top, f_sec, 844):
                d.text((118, y), line, fill=acc, font=f_sec)
                y += 52

            y += 56
            if is_bullets:
                f_bul = load_font(44, bold=True)
                for b in p["bullets"]:
                    draw_check_item(d, 118, y + 6, 42, acc)
                    for bl in wrap_text(d, b, f_bul, 780):
                        d.text((180, y), bl, fill=(255, 255, 255), font=f_bul)
                        y += 58
                    y += 42
            else:
                f_mid = load_font(64 if idx in (1, 4) else 52, bold=True)
                for line in wrap_text(d, mid, f_mid, 844):
                    d.text((118, y), line, fill=(255, 255, 255), font=f_mid)
                    y += 84 if idx in (1, 4) else 70

            # Alt CTA bandi
            d.rounded_rectangle([118, 1465, 962, 1615], radius=30, fill=acc)
            f_bot = load_font(36, bold=True)
            bot_lines = wrap_text(d, bot, f_bot, 780)
            by = 1540 - (len(bot_lines) * 46) // 2
            for bl in bot_lines:
                bw = d.textbbox((0, 0), bl, font=f_bot)[2]
                d.text((118 + (844 - bw) // 2, by), bl, fill=(255, 255, 255), font=f_bot)
                by += 46

            sp = REELS_DIR / f"_tmp_{p['slug']}_{idx}.png"
            img.save(sp, "PNG")
            tmp_files.append(sp)

        cmd = [
            "ffmpeg", "-y",
            "-framerate", "30", "-loop", "1", "-t", "3", "-i", str(tmp_files[0]),
            "-framerate", "30", "-loop", "1", "-t", "3", "-i", str(tmp_files[1]),
            "-framerate", "30", "-loop", "1", "-t", "3", "-i", str(tmp_files[2]),
            "-framerate", "30", "-loop", "1", "-t", "3", "-i", str(tmp_files[3]),
            "-f", "lavfi", "-t", "12", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-filter_complex", (
                "[0:v]fade=t=in:st=0:d=0.25,fade=t=out:st=2.75:d=0.25,format=yuv420p[v0];"
                "[1:v]fade=t=in:st=0:d=0.25,fade=t=out:st=2.75:d=0.25,format=yuv420p[v1];"
                "[2:v]fade=t=in:st=0:d=0.25,fade=t=out:st=2.75:d=0.25,format=yuv420p[v2];"
                "[3:v]fade=t=in:st=0:d=0.25,fade=t=out:st=2.75:d=0.25,format=yuv420p[v3];"
                "[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]"
            ),
            "-map", "[v]", "-map", "4:a",
            "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 or not out_mp4.exists():
            print(f"HATA ffmpeg ({p['slug']}): {res.stderr[-300:]}")
            return None
        return out_mp4
    finally:
        for tf in tmp_files:
            tf.unlink(missing_ok=True)


def main() -> None:
    for p in PRODUCTS:
        c = draw_cover(p)
        v = build_reel_video(p)
        c_kb = c.stat().st_size // 1024 if c.exists() else 0
        v_kb = v.stat().st_size // 1024 if v and v.exists() else 0
        print(f"[Assets] OK {p['slug']} | cover={c.name} ({c_kb} KB) | reel={v.name if v else 'NONE'} ({v_kb} KB)")


if __name__ == "__main__":
    main()