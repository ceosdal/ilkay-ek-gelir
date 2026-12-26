from __future__ import annotations

import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

PRODUCTS = [
    {
        "title": "7/24 Sosyal Medya Icerik ve Paylasim Otomasyonu | Yildiz Dijital Studyo",
        "price": "499.00",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/sosyal-medya.png",
        "description": (
            "Isletmeniz icin her gun duzenli icerik uretip paylasim yapmaya vakit bulamiyor musunuz?\n\n"
            "NELER DAHIL?\n"
            "- 30 gunluk hazir sektor bazli icerik takvimi ve kanca (hook) sablonlari\n"
            "- Facebook ve Instagram icin otomatik metin, hashtag ve gorsel uretim akisi\n"
            "- Adim adim Turkce kurulum rehberi (teknik bilgi gerektirmez)\n"
            "- Ilk yorumda satis linki yontemiyle organik erisim artirma stratejisi\n\n"
            "NASIL TESLIM EDILIR?\n"
            "Satin alma sonrasi tum dosyalar ve kurulum rehberi dijital olarak aninda teslim edilir.\n\n"
            "KIMLER ICIN?\n"
            "KOBI'ler, e-ticaret saticilari, yerel isletmeler ve dijital ajanslar.\n\n"
            "Yildiz Dijital Studyo Guvencesi: Kurulum sirasinda takildiginiz her noktada destek."
        ),
    },
    {
        "title": "WhatsApp ve DM Musteri Karsilama / Siparis Takip Otomasyonu",
        "price": "699.00",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/whatsapp-dm.png",
        "description": (
            "Gec donulen mesajlar yuzunden musteri kaybetmeye son verin.\n\n"
            "NELER DAHIL?\n"
            "- 7/24 otomatik hos geldiniz ve sik sorulan sorular (fiyat, kargo, konum) yanit akisi\n"
            "- Sicak musteriyi siparis veya randevuya yonlendiren hazir mesaj sablonlari\n"
            "- Musteri kayit ve takip tablosu entegrasyon rehberi\n"
            "- Adim adim Turkce kurulum dokumani\n\n"
            "NASIL TESLIM EDILIR?\n"
            "Odeme onaylandiktan sonra paketiniz dijital olarak aninda iletilir.\n\n"
            "KIMLER ICIN?\n"
            "Klinikler, guzellik merkezleri, e-ticaret magazalari ve hizmet sektoru isletmeleri.\n\n"
            "Yildiz Dijital Studyo Guvencesi: Net, uygulanabilir ve hizli sonuc odakli sistem."
        ),
    },
    {
        "title": "KOBI ve E-Ticaret Otomatik Raporlama / Teklif Sistemi (Excel & Python)",
        "price": "899.00",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/raporlama-teklif.png",
        "description": (
            "Her hafta saatlerce Excel tablosu doldurmak ve teklif hazirlamak zorunda kalmayin.\n\n"
            "NELER DAHIL?\n"
            "- Tek tikla profesyonel PDF teklif ve satis ozeti ureten hazir sistem\n"
            "- Gelir-gider, kar marji ve siparis takip dashboard sablonu\n"
            "- Kendi logonuz ve firma bilgilerinizle kolay ozellestirme rehberi\n"
            "- Teknik bilgi gerektirmeyen Turkce kullanim kilavuzu\n\n"
            "NASIL TESLIM EDILIR?\n"
            "Satin alma sonrasi dijital indirme paketi aninda teslim edilir.\n\n"
            "KIMLER ICIN?\n"
            "Ureticiler, toptancilar, e-ticaret markalari ve isletme sahipleri.\n\n"
            "Yildiz Dijital Studyo Guvencesi: Zaman ve maliyet tasarrufu garantili kurumsal yapi."
        ),
    },
]

def main() -> None:
    api_key = os.getenv("SHOPIER_API_KEY", "").strip()
    if not api_key:
        print("HATA: SHOPIER_API_KEY ortam degiskeni tanimli degil.")
        return

    failed = 0
    for item in PRODUCTS:
        payload = {
            "title": item["title"],
            "description": item["description"],
            "type": "digital",
            "priceData": {"currency": "TRY", "price": item["price"]},
            "stockQuantity": 999,
            "dispatchDuration": 1,
            "shippingPayer": "sellerPays",
            "media": [{"type": "image", "placement": 1, "url": item["image_url"]}],
        }
        req = urllib.request.Request(
            "https://api.shopier.com/v1/products",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="replace"))
                print(f"OK OLUSTURULDU: {item['title']} | ID: {body.get('id')} | URL: {body.get('url')}")
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", errors="replace")
            failed += 1
            print(f"HATA ({e.code}): {item['title']} -> {err[:300]}")
        except Exception as e:
            failed += 1
            print(f"HATA: {item['title']} -> {e}")

    if failed:
        sys.exit(1)

if __name__ == "__main__":
    main()
