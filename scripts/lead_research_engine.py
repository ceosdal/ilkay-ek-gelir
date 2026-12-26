from __future__ import annotations

import csv
import json
import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
BAD_EMAIL_PARTS = (
    "example.", "sentry", "wixpress", "noreply", "no-reply",
    ".png", ".jpg", ".webp", ".svg", "schema.org", "cloudflare",
)

PRODUCTS = {
    "sosyal": {
        "name": "7/24 Sosyal Medya İçerik & Paylaşım Otomasyonu (499 TL)",
        "url": "https://www.shopier.com/54707114",
    },
    "whatsapp": {
        "name": "WhatsApp ve DM Müşteri Karşılama / Sipariş Takip Otomasyonu (699 TL)",
        "url": "https://www.shopier.com/54707115",
    },
    "rapor": {
        "name": "KOBİ ve E-Ticaret Otomatik Raporlama / Teklif Sistemi (899 TL)",
        "url": "https://www.shopier.com/54707116",
    },
}

DEFAULT_TARGETS = [
    ("Kocaeli", "imalat"),
    ("Kocaeli", "guzellik merkezi"),
    ("Kocaeli", "dis klinigi"),
    ("Istanbul", "emlak"),
    ("Istanbul", "toptanci"),
    ("Istanbul", "oto servis"),
    ("Bursa", "tekstil"),
    ("Bursa", "mobilya"),
    ("Ankara", "teknik servis"),
    ("Izmir", "klinik"),
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def fetch_html(url: str, timeout: int = 8) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return resp.read(250_000).decode("utf-8", errors="ignore")


def search_duckduckgo(query: str, max_results: int = 20) -> list[str]:
    q = urllib.parse.quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={q}"
    try:
        html = fetch_html(url, timeout=12)
    except Exception:
        return []
    links = re.findall(r'class="result__a"[^>]+href="([^"]+)"', html)
    urls: list[str] = []
    for raw in links:
        if "uddg=" in raw:
            parsed = urllib.parse.parse_qs(urllib.parse.urlparse(raw).query)
            target = parsed.get("uddg", [""])[0]
        else:
            target = raw
        if target.startswith("http") and not any(
            skip in target.lower()
            for skip in ("instagram.com", "facebook.com", "linkedin.com", "youtube.com", "trendyol.com", "hepsiburada.com", "armut.com", "sahibinden.com", "yelp.", "tripadvisor.")
        ):
            base = f"{urllib.parse.urlparse(target).scheme}://{urllib.parse.urlparse(target).netloc}"
            if base not in urls:
                urls.append(base)
        if len(urls) >= max_results:
            break
    return urls


def extract_email(html: str) -> str:
    for m in EMAIL_RE.findall(html):
        low = m.lower()
        if any(b in low for b in BAD_EMAIL_PARTS):
            continue
        if len(low) <= 60:
            return low
    return ""


def analyze_business(url: str, city: str, sector: str) -> dict | None:
    try:
        html = fetch_html(url, timeout=8)
    except Exception:
        return None

    low = html.lower()
    email = extract_email(html)
    if not email:
        # /iletisim sayfasini da dene
        for path in ("/iletisim", "/contact"):
            try:
                c_html = fetch_html(url.rstrip("/") + path, timeout=6)
                email = extract_email(c_html)
                if email:
                    break
            except Exception:
                continue
    if not email:
        return None

    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    name = re.sub(r"\s+", " ", title_m.group(1)).strip()[:70] if title_m else urllib.parse.urlparse(url).netloc

    has_wa = ("wa.me/" in low) or ("api.whatsapp.com" in low) or ("whatsapp" in low)
    has_ig = "instagram.com/" in low
    has_fb = "facebook.com/" in low

    score = 50
    reasons: list[str] = []
    if sector in ("imalat", "toptanci", "tekstil", "mobilya", "teknik servis"):
        product_key = "rapor"
        score += 30
        reasons.append("Teklif ve siparis/raporlama odakli B2B sektor")
    elif not has_wa:
        product_key = "whatsapp"
        score += 35
        reasons.append("Sitede aktif WhatsApp/hizli musteri karsilama akisi gorunmuyor")
    elif not (has_ig and has_fb):
        product_key = "sosyal"
        score += 25
        reasons.append("Sosyal medya baglantilari eksik veya duzensiz gorunuyor")
    else:
        product_key = "sosyal"
        score += 15
        reasons.append("Duzenli icerik ve donusum otomasyonu ile erisim artirilabilir")

    prod = PRODUCTS[product_key]
    reason_text = "; ".join(reasons)

    subject = f"{name[:35]} icin kisa bir otomasyon onerisi"
    body = (
        f"Merhaba {name} ekibi,\n\n"
        f"{city} ve cevresi dahil Turkiye genelindeki isletmeler icin hazir dijital otomasyon sistemleri gelistiren Yildiz Dijital Studyo'dan yaziyoruz.\n\n"
        f"Web sitenizi ({url}) kisaca inceledigimizde su firsati gorduk: {reason_text}.\n\n"
        f"Teknik bilgi gerektirmeden hemen devreye alabileceginiz ilgili sistemimiz:\n"
        f"- {prod['name']}\n"
        f"- Inceleme linki: {prod['url']}\n\n"
        f"Dilerseniz isletmenize uygun ornek akisi kisa bir mesajla paylasabiliriz.\n\n"
        f"Iyi calismalar,\n"
        f"Yildiz Dijital Studyo"
    )

    return {
        "isletme_adi": name,
        "sehir": city,
        "sektor": sector,
        "website": url,
        "email": email,
        "ihtiyac_skoru": min(score, 100),
        "tespit_edilen_eksik": reason_text,
        "onerilen_urun": prod["name"],
        "shopier_linki": prod["url"],
        "mail_konusu": subject,
        "mail_metni": body,
    }


def main() -> None:
    target_count = 100
    seen_path = Path("data/seen_leads.json")
    seen_path.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    if seen_path.exists():
        try:
            seen = set(json.loads(seen_path.read_text(encoding="utf-8")))
        except Exception:
            seen = set()

    leads: list[dict] = []
    for city, sector in DEFAULT_TARGETS:
        if len(leads) >= target_count:
            break
        query = f"{city} {sector} iletisim"
        print(f"Taraniyor: {query}")
        urls = search_duckduckgo(query, max_results=25)
        for u in urls:
            if len(leads) >= target_count:
                break
            if u in seen:
                continue
            item = analyze_business(u, city, sector)
            if item:
                seen.add(u)
                leads.append(item)
                print(f"  [{len(leads)}/{target_count}] {item['email']} | Skor: {item['ihtiyac_skoru']} | {item['onerilen_urun'][:25]}")

    leads.sort(key=lambda x: x["ihtiyac_skoru"], reverse=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = Path("output/daily_leads")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"leads_{today}.csv"

    fieldnames = [
        "isletme_adi", "sehir", "sektor", "website", "email",
        "ihtiyac_skoru", "tespit_edilen_eksik", "onerilen_urun",
        "shopier_linki", "mail_konusu", "mail_metni",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)

    seen_path.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TAMAM: {len(leads)} isletme analiz edildi -> {csv_path}")


if __name__ == "__main__":
    main()
