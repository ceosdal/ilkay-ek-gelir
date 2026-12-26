from __future__ import annotations

import csv
import json
import re
import socket
import ssl
import subprocess
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
BAD_EMAIL_PARTS = (
    "example.", "sentry", "wixpress", "noreply", "no-reply", "donotreply",
    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".css", ".js", "schema.org",
    "cloudflare", "w3.org", "googleapis", "yourdomain", "domain.com",
)
SKIP_DOMAINS = (
    "instagram.com", "facebook.com", "linkedin.com", "youtube.com",
    "twitter.com", "x.com", "tiktok.com", "trendyol.com", "hepsiburada.com",
    "n11.com", "armut.com", "sahibinden.com", "yelp.", "tripadvisor.",
    "wikipedia.org", "yandex.", "google.", "eksisozluk.com", "hurriyet.",
    "milliyet.", "sabah.", "kariyer.net",
)

# 3 canli Shopier urunu (katalogdan okunur, yoksa varsayilan kullanilir)
DEFAULT_PRODUCTS = {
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
    ("Antalya", "guzellik merkezi"),
    ("Konya", "makina imalat"),
    ("Gaziantep", "toptanci"),
    ("Adana", "dis klinigi"),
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

_MX_CACHE: dict[str, bool] = {}


def load_products() -> dict[str, dict[str, str]]:
    cat_path = Path("data/shopier_catalog.json")
    if not cat_path.exists():
        return DEFAULT_PRODUCTS
    try:
        data = json.loads(cat_path.read_text(encoding="utf-8"))
        out = dict(DEFAULT_PRODUCTS)
        for p in data.get("products", []):
            slug = (p.get("slug") or "").lower()
            entry = {
                "name": f"{p.get('name')} ({int(float(p.get('price', 0)))} TL)",
                "url": p.get("conversion_url", ""),
            }
            if "sosyal" in slug:
                out["sosyal"] = entry
            elif "whatsapp" in slug or "dm" in slug:
                out["whatsapp"] = entry
            elif "rapor" in slug or "teklif" in slug:
                out["rapor"] = entry
        return out
    except Exception:
        return DEFAULT_PRODUCTS


def has_valid_mx(domain: str) -> bool:
    domain = domain.lower().strip().rstrip(".")
    if domain in _MX_CACHE:
        return _MX_CACHE[domain]
    ok = False
    # 1. DNS A/MX kontrolu (standart kutuphane)
    try:
        res = subprocess.run(
            ["nslookup", "-type=mx", domain],
            capture_output=True, text=True, timeout=6
        )
        out = (res.stdout or "").lower()
        if "mail exchanger" in out or "mx preference" in out:
            ok = True
    except Exception:
        pass
    if not ok:
        try:
            socket.gethostbyname(domain)
            ok = True
        except Exception:
            ok = False
    _MX_CACHE[domain] = ok
    return ok


def fetch_html(url: str, timeout: int = 8) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return resp.read(300_000).decode("utf-8", errors="ignore")


def search_duckduckgo(query: str, max_results: int = 25) -> list[str]:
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
        if target.startswith("http") and not any(s in target.lower() for s in SKIP_DOMAINS):
            p = urllib.parse.urlparse(target)
            base = f"{p.scheme}://{p.netloc}"
            if base not in urls:
                urls.append(base)
        if len(urls) >= max_results:
            break
    return urls


def extract_verified_emails(html: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen_e: set[str] = set()
    for m in EMAIL_RE.findall(html):
        low = m.lower().strip()
        if low in seen_e or len(low) > 65:
            continue
        if any(b in low for b in BAD_EMAIL_PARTS):
            continue
        domain = low.split("@", 1)[1]
        if "." not in domain:
            continue
        if has_valid_mx(domain):
            status = "MX_DOGRULANDI"
            seen_e.add(low)
            found.append((low, status))
        if len(found) >= 2:
            break
    return found


def detect_ecommerce(low_html: str) -> str:
    if "shopify" in low_html:
        return "Shopify"
    if "woocommerce" in low_html or "wp-content" in low_html:
        return "WordPress/WooCommerce"
    if "ticimax" in low_html:
        return "Ticimax"
    if "ideasoft" in low_html:
        return "IdeaSoft"
    if "ikas" in low_html:
        return "ikas"
    return "Standart/Ozel"


def analyze_business(url: str, city: str, sector: str, products: dict[str, dict[str, str]]) -> dict | None:
    try:
        html = fetch_html(url, timeout=8)
    except Exception:
        return None

    low = html.lower()
    verified = extract_verified_emails(html)
    if not verified:
        for path in ("/iletisim", "/contact", "/hakkimizda"):
            try:
                c_html = fetch_html(url.rstrip("/") + path, timeout=6)
                verified = extract_verified_emails(c_html)
                if verified:
                    low += " " + c_html.lower()
                    break
            except Exception:
                continue
    if not verified:
        return None

    primary_email, mx_status = verified[0]
    alt_email = verified[1][0] if len(verified) > 1 else ""

    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    name = re.sub(r"\s+", " ", title_m.group(1)).strip()[:70] if title_m else urllib.parse.urlparse(url).netloc

    # Derin sinyal analizi
    has_wa = ("wa.me/" in low) or ("api.whatsapp.com" in low) or ("whatsapp" in low)
    has_ig = "instagram.com/" in low
    has_fb = "facebook.com/" in low
    has_form = "<form" in low
    has_ssl = url.startswith("https://")
    has_mobile_meta = "viewport" in low
    has_teklif = ("teklif" in low) or ("siparis" in low) or ("fiyat al" in low)
    platform = detect_ecommerce(low)

    findings: list[str] = []
    scores = {"sosyal": 40, "whatsapp": 40, "rapor": 40}

    if not has_wa:
        scores["whatsapp"] += 40
        findings.append("Sitede aktif WhatsApp/hizli karsilama butonu yok")
    if not has_form:
        scores["whatsapp"] += 10
        findings.append("Musteri talep/iletisim formu eksik")

    if not has_ig and not has_fb:
        scores["sosyal"] += 45
        findings.append("Sitede Instagram ve Facebook baglantisi yok")
    elif not (has_ig and has_fb):
        scores["sosyal"] += 25
        findings.append("Sosyal medya kanallarindan biri eksik")

    if sector in ("imalat", "makina imalat", "toptanci", "tekstil", "mobilya", "teknik servis") or has_teklif:
        scores["rapor"] += 45
        findings.append("Teklif/siparis/raporlama odakli B2B veya satis yapisi")
    if platform in ("Shopify", "WordPress/WooCommerce", "Ticimax", "IdeaSoft", "ikas"):
        scores["rapor"] += 15
        findings.append(f"E-ticaret altyapisi tespit edildi ({platform})")

    if not has_ssl:
        findings.append("SSL (HTTPS) eksik")
    if not has_mobile_meta:
        findings.append("Mobil uyum etiketi eksik")

    best_key = max(scores, key=lambda k: scores[k])
    best_score = min(scores[best_key], 100)
    prod = products[best_key]
    detail_text = " | ".join(findings) if findings else "Duzenli otomasyon ile donusum artisi potansiyeli"

    subject = f"{name[:35]} icin kisa bir otomasyon onerisi"
    body = (
        f"Merhaba {name} ekibi,\n\n"
        f"Turkiye genelindeki isletmeler icin hazir dijital otomasyon sistemleri gelistiren Yildiz Dijital Studyo'dan yaziyoruz.\n\n"
        f"Web sitenizi ({url}) inceledigimizde su gelisim alanlarini tespit ettik:\n"
        f"- {detail_text}\n\n"
        f"Bu ihtiyaca yonelik dogrudan kullanabileceginiz hazir sistemimiz:\n"
        f"- {prod['name']}\n"
        f"- Inceleme ve aninda teslimat: {prod['url']}\n\n"
        f"Dilerseniz isletmenize uygun ornek akisi kisa bir mesajla iletebiliriz.\n\n"
        f"Iyi calismalar,\n"
        f"Yildiz Dijital Studyo"
    )

    return {
        "isletme_adi": name,
        "sehir": city,
        "sektor": sector,
        "website": url,
        "email": primary_email,
        "email_durumu": mx_status,
        "yedek_email": alt_email,
        "altyapi": platform,
        "whatsapp_var": "EVET" if has_wa else "HAYIR",
        "instagram_var": "EVET" if has_ig else "HAYIR",
        "facebook_var": "EVET" if has_fb else "HAYIR",
        "ihtiyac_skoru": best_score,
        "derin_analiz_bulgulari": detail_text,
        "onerilen_urun": prod["name"],
        "shopier_linki": prod["url"],
        "mail_konusu": subject,
        "mail_metni": body,
    }


def main() -> None:
    target_count = 100
    products = load_products()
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
            item = analyze_business(u, city, sector, products)
            if item:
                seen.add(u)
                leads.append(item)
                print(f"  [{len(leads)}/{target_count}] {item['email']} ({item['email_durumu']}) | Skor: {item['ihtiyac_skoru']} | {item['onerilen_urun'][:25]}")

    leads.sort(key=lambda x: x["ihtiyac_skoru"], reverse=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = Path("output/daily_leads")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"leads_{today}.csv"

    fieldnames = [
        "isletme_adi", "sehir", "sektor", "website",
        "email", "email_durumu", "yedek_email",
        "altyapi", "whatsapp_var", "instagram_var", "facebook_var",
        "ihtiyac_skoru", "derin_analiz_bulgulari",
        "onerilen_urun", "shopier_linki",
        "mail_konusu", "mail_metni",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)

    seen_path.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TAMAM: {len(leads)} dogrulanmis isletme analiz edildi -> {csv_path}")


if __name__ == "__main__":
    main()
