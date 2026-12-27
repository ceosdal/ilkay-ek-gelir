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
        "tag": "YILDIZ DIJITAL STUDYO",
        "title": "7/24 SOSYAL MEDYA\nOTOMASYONU",
        "subtitle": "30 Gunluk Hazir Takvim + Otomatik Icerik",
        "bullets": [
            "Sektor bazli hazir kanca ve metinler",
            "Aninda dijital teslimat ve kurulum",
            "Teknik bilgi gerektirmeyen Turkce rehber",
        ],
        "price": "499 TL",
        "accent": (124, 58, 237),
        "hook": "HER GUN 'NE PAYLASACAGIM?'\nDERDINE SON!",
    },
    {
        "slug": "whatsapp-dm",
        "tag": "YILDIZ DIJITAL STUDYO",
        "title": "WHATSAPP & DM\nSATIS OTOMASYONU",
        "subtitle": "7/24 Otomatik Karsilama + Siparis Takip",
        "bullets": [
            "Gece gelen musteriye aninda yanit",
            "Sicak musteriyi siparise yonlendiren akis",
            "Hazir mesaj sablonlari + kurulum destegi",
        ],
        "price": "699 TL",
        "accent": (16, 185, 129),
        "hook": "GECE 23:00'TE YAZAN\nMUSTERIYI KAYBETME!",
    },
    {
        "slug": "raporlama-teklif",
        "tag": "YILDIZ DIJITAL STUDYO",
        "title": "EXCEL & PDF\nRAPORLAMA SISTEMI",
        "subtitle": "Tek Tikla Teklif + Kar-Zarar Takibi",
        "bullets": [
            "Aninda Dijital Teslimat",
            "Adim Adim Turkce Kurulum Rehberi",
            "Kurulum Destegi & Guvence",
        ],
        "price": "899 TL",
        "accent": (99, 102, 241),
        "hook": "SAATLERCE EXCEL VE PDF\nHAZIRLAMAYA SON!",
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


def draw_cover(p: dict) -> Path:
    img = Image.new("RGB", (1080, 1080), (15, 23, 42))
    d = ImageDraw.Draw(img)
    acc = p["accent"]

    # Cerceve ve kart
    d.rounded_rectangle([54, 54, 1026, 1026], radius=36, fill=(24, 33, 56), outline=acc, width=4)
    d.text((110, 115), p["tag"], fill=(148, 163, 184), font=load_font(28, bold=True))
    d.multiline_text((110, 195), p["title"], fill=(255, 255, 255), font=load_font(68, bold=True), spacing=14)
    d.text((110, 395), p["subtitle"], fill=(203, 213, 225), font=load_font(34))
    d.line([(110, 465), (970, 465)], fill=(51, 65, 85), width=2)

    y = 515
    for b in p["bullets"]:
        d.ellipse([110, y + 10, 134, y + 34], fill=acc)
        d.text((155, y + 4), b, fill=(241, 245, 249), font=load_font(34))
        y += 74

    # Fiyat rozeti
    d.rounded_rectangle([110, 815, 430, 920], radius=22, fill=acc)
    d.text((168, 842), p["price"], fill=(255, 255, 255), font=load_font(48, bold=True))
    d.text((545, 852), "SHOPIER GUVENCESIYLE", fill=(148, 163, 184), font=load_font(28, bold=True))

    out = COVERS_DIR / f"{p['slug']}.png"
    img.save(out, "PNG")
    return out


def build_reel_video(p: dict) -> Path | None:
    if not shutil.which("ffmpeg"):
        print("UYARI: ffmpeg bulunamadi, video uretimi atlandi.")
        return None

    acc = p["accent"]
    slides = [
        (p["tag"], p["hook"], "Detaylar birazdan..."),
        (p["title"].replace("\n", " "), "\n\n".join(f"• {b}" for b in p["bullets"]), p["subtitle"]),
        ("ANINDA DIJITAL TESLIMAT", f"{p['price']}\nSHOPIER GUVENCESIYLE", "Link ilk yorumda!"),
    ]
    tmp_files: list[Path] = []
    for idx, (top, mid, bot) in enumerate(slides, 1):
        img = Image.new("RGB", (1080, 1920), (15, 23, 42))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([60, 180, 1020, 1740], radius=48, fill=(24, 33, 56), outline=acc, width=6)
        d.text((120, 270), top, fill=acc, font=load_font(36, bold=True))
        d.multiline_text((120, 560), mid, fill=(255, 255, 255), font=load_font(60 if idx != 2 else 44, bold=True), spacing=24)
        d.rounded_rectangle([120, 1460, 960, 1600], radius=28, fill=acc)
        d.text((170, 1502), bot, fill=(255, 255, 255), font=load_font(40, bold=True))
        slide_path = REELS_DIR / f"_tmp_{p['slug']}_{idx}.png"
        img.save(slide_path, "PNG")
        tmp_files.append(slide_path)

    out_mp4 = REELS_DIR / f"{p['slug']}.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", "3", "-i", str(tmp_files[0]),
        "-loop", "1", "-t", "3", "-i", str(tmp_files[1]),
        "-loop", "1", "-t", "3", "-i", str(tmp_files[2]),
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]",
        "-map", "[v]", "-r", "30", "-c:v", "libx264", "-movflags", "+faststart",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for tf in tmp_files:
        tf.unlink(missing_ok=True)
    return out_mp4 if res.returncode == 0 and out_mp4.exists() else None


def main() -> None:
    for p in PRODUCTS:
        c = draw_cover(p)
        v = build_reel_video(p)
        print(f"[Assets] OK {p['slug']} | cover={c.name} | reel={v.name if v else 'NONE'}")


if __name__ == "__main__":
    main()
