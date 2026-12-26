from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

PROMOS = [
    {
        "id": "54707114",
        "url": "https://www.shopier.com/54707114",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/sosyal-medya.png",
        "message": (
            "Esnaf ve KOBI'ler icin en buyuk zaman kaybi: 'Bugun ne paylasacagiz?'\n\n"
            "Sosyal medyada duzenli icerik uretip paylasim yapamayan isletmeler her gun musteri kaybediyor.\n\n"
            "Yildiz Dijital Studyo olarak hazirladigimiz 7/24 Sosyal Medya Otomasyonu ile:\n"
            "• 30 gunluk hazir sektor bazli icerik takvimi ve kanca sablonlari\n"
            "• Otomatik metin, hashtag ve gorsel uretim akisi\n"
            "• Teknik bilgi gerektirmeyen Turkce kurulum rehberi\n\n"
            "Aninda dijital teslimat ve kurulum destegiyle. Incelemek isteyenler icin Shopier linki ilk yorumda!"
        ),
        "comment": "7/24 Sosyal Medya Icerik ve Paylasim Otomasyonu (499 TL — Shopier Guvencesiyle Aninda Teslimat): https://www.shopier.com/54707114",
    },
    {
        "id": "54707115",
        "url": "https://www.shopier.com/54707115",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/whatsapp-dm.png",
        "message": (
            "Gece 23:00'te 'Fiyat nedir?' yazan musteriye sabah dondugunuzde o satis coktan kacmis oluyor.\n\n"
            "Hizli yanit veren isletme kazanir. WhatsApp ve DM Musteri Karsilama / Siparis Takip Otomasyonu ile:\n"
            "• 7/24 otomatik hos geldiniz ve sik sorulan sorular yanit akisi\n"
            "• Sicak musteriyi randevu veya siparise yonlendiren hazir mesaj sablonlari\n"
            "• Musteri kayit ve takip tablosu entegrasyonu\n\n"
            "Detaylar ve aninda dijital teslimat linki ilk yorumda!"
        ),
        "comment": "WhatsApp ve DM Musteri Karsilama / Siparis Takip Otomasyonu (699 TL — Shopier Guvencesiyle): https://www.shopier.com/54707115",
    },
    {
        "id": "54707116",
        "url": "https://www.shopier.com/54707116",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/raporlama-teklif.png",
        "message": (
            "Her hafta saatlerce Excel tablosu doldurup musterilere tek tek PDF teklif hazirlamak zorunda degilsiniz.\n\n"
            "KOBI'ler, ureticiler ve e-ticaret saticilari icin hazirladigimiz sistemle:\n"
            "• Tek tikla profesyonel PDF teklif ve satis ozeti\n"
            "• Gelir-gider, kar marji ve siparis takip dashboard sablonu\n"
            "• Kendi logonuzla kolay ozellestirme rehberi\n\n"
            "Incelemek ve aninda teslim almak icin Shopier linki ilk yorumda!"
        ),
        "comment": "KOBI ve E-Ticaret Otomatik Raporlama / Teklif Sistemi (899 TL — Shopier Guvencesiyle): https://www.shopier.com/54707116",
    },
]

def post_form(url: str, data: dict[str, str]) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))

def main() -> None:
    page_id = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    version = os.getenv("FACEBOOK_GRAPH_VERSION", "v20.0").strip() or "v20.0"

    if not page_id or not token:
        print("HATA: FACEBOOK_PAGE_ID veya FACEBOOK_PAGE_ACCESS_TOKEN eksik.")
        sys.exit(1)

    # Gun ve saate gore 3 urunu esit rotasyonla sec
    now = datetime.now(timezone.utc)
    slot = (now.timetuple().tm_yday * 2 + (1 if now.hour >= 12 else 0)) % len(PROMOS)
    promo = PROMOS[slot]
    print(f"Secilen urun [{slot + 1}/3]: {promo['id']} - {promo['url']}")

    try:
        # 1. Kapak gorselli gonderiyi Facebook sayfasina yayinla
        photo_url = f"https://graph.facebook.com/{version}/{page_id}/photos"
        photo_res = post_form(photo_url, {
            "url": promo["image_url"],
            "caption": promo["message"],
            "access_token": token,
        })
        post_id = photo_res.get("post_id") or photo_res.get("id")
        print(f"OK GONDERI YAYINLANDI | post_id: {post_id}")

        # 2. Shopier linkini ilk yorum olarak otomatik ekle
        if post_id:
            comment_url = f"https://graph.facebook.com/{version}/{post_id}/comments"
            comment_res = post_form(comment_url, {
                "message": promo["comment"],
                "access_token": token,
            })
            print(f"OK ILK YORUM EKLENDI | comment_id: {comment_res.get('id')}")
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        print(f"HATA ({e.code}): {err[:400]}")
        sys.exit(1)
    except Exception as e:
        print(f"HATA: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
