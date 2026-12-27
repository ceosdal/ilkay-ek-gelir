from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

TR_TZ = timezone(timedelta(hours=3))

# Gunde 5 paylasim saati (TR saati)
TARGET_HOURS = {9, 12, 15, 18, 21}
# Yuksek organik erisim icin bu saatlerde 9:16 MP4 video paylasilir
VIDEO_HOURS = {12, 18}

PROMOS = [
    {
        "id": "54707114",
        "slug": "sosyal-medya",
        "url": "https://www.shopier.com/54707114",
        "title": "7/24 Sosyal Medya İçerik Otomasyonu",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/sosyal-medya.png",
        "variants": [
            (
                "Esnaf ve KOBİ'ler için en büyük zaman kaybı: 'Bugün ne paylaşacağız?'\n\n"
                "Sosyal medyada düzenli içerik üretemeyen işletmeler her gün potansiyel müşteri kaybediyor.\n\n"
                "Yıldız Dijital Stüdyo 7/24 Sosyal Medya Otomasyonu ile:\n"
                "• 30 günlük hazır sektör bazlı içerik takvimi ve kanca şablonları\n"
                "• Otomatik metin, hashtag ve görsel üretim akışı\n"
                "• Teknik bilgi gerektirmeyen Türkçe kurulum rehberi\n\n"
                "Anında dijital teslimat. İncelemek için Shopier linki ilk yorumda!",
                "7/24 Sosyal Medya İçerik ve Paylaşım Otomasyonu (499 TL — Shopier Güvencesiyle): https://www.shopier.com/54707114",
            ),
            (
                "Ajansa her ay yüksek bütçe ayırmadan sayfanızı düzenli ve profesyonel tutmak ister misiniz?\n\n"
                "Hazırladığımız 7/24 Sosyal Medya Otomasyon paketiyle haftalık içerik planınız dakikalar içinde hazır olur:\n"
                "• Müşteri çeken kanca cümleleri ve çağrı (CTA) şablonları\n"
                "• Türkçe adım adım kurulum rehberi\n"
                "• Tek seferlik ödeme, anında dijital teslimat\n\n"
                "İncelemek isteyenler için güvenli Shopier bağlantısı ilk yorumda.",
                "Paketi hemen incele (499 TL — Anında Dijital Teslimat): https://www.shopier.com/54707114",
            ),
            (
                "Sayfanızda haftalarca paylaşım yapılmayınca müşteriler 'Acaba hâlâ aktifler mi?' diye düşünüyor.\n\n"
                "Küçük işletmeler ve hizmet verenler için tasarlanan 30 günlük içerik & paylaşım sistemiyle "
                "düzenli görünürlük kurmak çok daha kolay.\n\n"
                "Detaylar ve Shopier sipariş linki hemen ilk yorumda!",
                "Detaylar ve Shopier güvencesiyle sipariş (499 TL): https://www.shopier.com/54707114",
            ),
        ],
    },
    {
        "id": "54707115",
        "slug": "whatsapp-dm",
        "url": "https://www.shopier.com/54707115",
        "title": "WhatsApp & DM Müşteri Karşılama Otomasyonu",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/whatsapp-dm.png",
        "variants": [
            (
                "Gece 23:00'te 'Fiyat nedir?' yazan müşteriye sabah döndüğünüzde o satış çoğu zaman kaçmış oluyor.\n\n"
                "Hızlı yanıt veren işletme kazanır. WhatsApp ve DM Müşteri Karşılama / Sipariş Takip Otomasyonu ile:\n"
                "• 7/24 otomatik hoş geldiniz ve SSS yanıt akışı\n"
                "• Sıcak müşteriyi randevu veya siparişe yönlendiren hazır mesaj şablonları\n"
                "• Müşteri kayıt ve takip tablosu entegrasyonu\n\n"
                "Detaylar ve anında dijital teslimat linki ilk yorumda!",
                "WhatsApp ve DM Müşteri Karşılama / Sipariş Takip Otomasyonu (699 TL — Shopier): https://www.shopier.com/54707115",
            ),
            (
                "Her gün aynı soruları ('Kargo var mı?', 'Fiyat ne kadar?', 'Adres neresi?') tek tek yazmaktan yorulmadınız mı?\n\n"
                "Hazır mesaj akışları ve takip tablosu sayesinde hem zamandan tasarruf edin hem de hiçbir sıcak müşteriyi kaçırmayın.\n\n"
                "Türkçe kurulum rehberiyle anında teslim. Link ilk yorumda!",
                "Hazır WhatsApp & DM otomasyon paketini incele (699 TL): https://www.shopier.com/54707115",
            ),
            (
                "Klinik, butik, güzellik merkezi veya e-ticaret… DM'de ilk 5 dakikada dönüş yapan işletmeler çok daha fazla satış kapatıyor.\n\n"
                "7/24 karşılama ve sipariş takip sistemimizin tüm detaylarını ve kurulum rehberini Shopier üzerinden anında teslim alabilirsiniz.\n\n"
                "Sipariş ve inceleme linki ilk yorumda!",
                "Shopier güvencesiyle hemen incele (699 TL — Anında Teslimat): https://www.shopier.com/54707115",
            ),
        ],
    },
    {
        "id": "54707116",
        "slug": "raporlama-teklif",
        "url": "https://www.shopier.com/54707116",
        "title": "Excel & PDF Otomatik Raporlama ve Teklif Sistemi",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/raporlama-teklif.png",
        "variants": [
            (
                "Her hafta saatlerce Excel tablosu doldurup müşterilere tek tek PDF teklif hazırlamak zorunda değilsiniz.\n\n"
                "KOBİ'ler, üreticiler ve e-ticaret satıcıları için hazırladığımız sistemle:\n"
                "• Tek tıkla profesyonel PDF teklif ve satış özeti\n"
                "• Gelir-gider, kâr marjı ve sipariş takip dashboard şablonu\n"
                "• Kendi logonuzla kolay özelleştirme rehberi\n\n"
                "İncelemek ve anında teslim almak için Shopier linki ilk yorumda!",
                "KOBİ ve E-Ticaret Otomatik Raporlama / Teklif Sistemi (899 TL — Shopier): https://www.shopier.com/54707116",
            ),
            (
                "Müşteriye dağınık mesaj yerine logolu, net ve profesyonel PDF teklif gönderdiğinizde güven algısı anında değişir.\n\n"
                "Excel bilen herkesin dakikalar içinde kullanabileceği Teklif & Kâr-Zarar Takip Sistemi:\n"
                "• Otomatik toplam, KDV ve kâr marjı hesabı\n"
                "• Tek tıkla temiz PDF çıktı\n"
                "• Türkçe kurulum rehberi ve destek\n\n"
                "Güvenli Shopier bağlantısı ilk yorumda.",
                "Excel & PDF Raporlama / Teklif Sistemi (899 TL — Shopier): https://www.shopier.com/54707116",
            ),
            (
                "Ay sonunda 'Bu ay gerçekte ne kadar kâr ettik?' sorusuna 5 saniyede cevap alabiliyor musunuz?\n\n"
                "Sipariş, gelir-gider ve teklif süreçlerinizi tek dosyada toplayan hazır şablon paketiyle karmaşaya son verin.\n\n"
                "İncelemek için Shopier linki ilk yorumda!",
                "Anında dijital teslimatla incele (899 TL — Shopier Güvencesiyle): https://www.shopier.com/54707116",
            ),
        ],
    },
]


def post_form(url: str, data: dict[str, str], timeout: int = 30) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def post_multipart(
    url: str,
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
    content_type: str,
    timeout: int = 120,
) -> dict:
    boundary = uuid.uuid4().hex
    parts: list[bytes] = []
    for key, val in fields.items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
                f"{val}\r\n"
            ).encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        + file_path.read_bytes()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    req = urllib.request.Request(
        url,
        data=b"".join(parts),
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def publish_video(version: str, page_id: str, token: str, title: str, message: str, video_path: Path) -> str | None:
    url = f"https://graph-video.facebook.com/{version}/{page_id}/videos"
    res = post_multipart(
        url=url,
        fields={
            "title": title,
            "description": message,
            "access_token": token,
        },
        file_field="source",
        file_path=video_path,
        content_type="video/mp4",
        timeout=120,
    )
    return res.get("post_id") or res.get("id")


def publish_photo(version: str, page_id: str, token: str, image_url: str, message: str, cover_path: Path) -> str | None:
    url = f"https://graph.facebook.com/{version}/{page_id}/photos"
    if cover_path.exists():
        res = post_multipart(
            url=url,
            fields={"caption": message, "access_token": token},
            file_field="source",
            file_path=cover_path,
            content_type="image/png",
            timeout=60,
        )
    else:
        res = post_form(
            url,
            {"url": image_url, "caption": message, "access_token": token},
        )
    return res.get("post_id") or res.get("id")


def with_caption_link(message: str, url: str) -> str:
    if url in message:
        return message
    lines = message.rstrip().splitlines()
    if lines and "ilk yorumda" in lines[-1].lower():
        lines[-1] = f"Anında dijital teslimat — Shopier güvencesiyle incele: {url}"
        return "\n".join(lines)
    return f"{message.rstrip()}\n\nShopier güvencesiyle incele: {url}"


def add_first_comment(version: str, post_id: str, token: str, message: str) -> None:
    comment_url = f"https://graph.facebook.com/{version}/{post_id}/comments"
    for attempt in range(2):
        try:
            res = post_form(comment_url, {"message": message, "access_token": token})
            print(f"OK İLK YORUM EKLENDİ | comment_id: {res.get('id')}")
            return
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code == 403 or "(#200)" in body:
                print(
                    "UYARI: İlk yorum için Meta yetkisi yok (Shopier linki açıklama metninde zaten paylaşıldı). "
                    f"İstersen token'a pages_manage_engagement izni ekleyebilirsin. Detay: {body[:200]}"
                )
                return
            if attempt == 0:
                time.sleep(6)
            else:
                print(f"UYARI: İlk yorum eklenemedi (ana gönderi yayında): {exc.code} {body[:200]}")
        except Exception as exc:
            if attempt == 0:
                time.sleep(6)
            else:
                print(f"UYARI: İlk yorum eklenemedi (ana gönderi yayında): {exc}")


def main() -> None:
    now_tr = datetime.now(TR_TZ)
    force = os.getenv("FORCE_PUBLISH", "").strip().lower() in ("1", "true", "yes")

    state_path = Path("data/fb_last_slot.json")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    slot_key = now_tr.strftime("%Y-%m-%d-%H")

    state_data: dict = {}
    if state_path.exists():
        try:
            raw = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                state_data = raw
        except Exception:
            state_data = {}

    last_slot = str(state_data.get("last_slot", ""))
    last_mode = str(state_data.get("mode", ""))

    if not force:
        if now_tr.hour not in TARGET_HOURS:
            print(f"SKIP: Şimdi TR {now_tr.strftime('%H:%M')} - hedef paylaşım saatleri: {sorted(TARGET_HOURS)}")
            return
        if last_slot == slot_key:
            print(f"SKIP: Bu saat diliminde ({slot_key}) zaten paylaşım yapıldı.")
            return

    page_id = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    version = os.getenv("FACEBOOK_GRAPH_VERSION", "v20.0").strip() or "v20.0"

    if not page_id or not token:
        print("HATA: FACEBOOK_PAGE_ID veya FACEBOOK_PAGE_ACCESS_TOKEN eksik.")
        sys.exit(1)

    day_num = now_tr.timetuple().tm_yday
    idx = (day_num * 5 + now_tr.hour) % len(PROMOS)
    promo = PROMOS[idx]
    v_idx = (day_num + now_tr.hour) % len(promo["variants"])
    message, comment = promo["variants"][v_idx]
    message = with_caption_link(message, promo["url"])

    cover_path = Path("output/shopier_covers") / f"{promo['slug']}.png"
    video_path = Path("output/shopier_reels") / f"{promo['slug']}.mp4"
    want_video = (now_tr.hour in VIDEO_HOURS) or (force and last_mode != "video")

    print(f"Seçilen ürün [{idx + 1}/3] varyasyon [{v_idx + 1}/3]: {promo['id']} ({promo['slug']}) | hedef={'video' if want_video else 'photo'}")

    post_id: str | None = None
    used_mode = "photo"
    try:
        if want_video and video_path.exists():
            try:
                post_id = publish_video(version, page_id, token, promo["title"], message, video_path)
                used_mode = "video"
                print(f"OK VİDEO YAYINLANDI | post_id: {post_id}")
            except Exception as v_exc:
                print(f"UYARI: Video yüklemesi başarısız, görsel yayınına düşülüyor: {v_exc}")

        if not post_id:
            post_id = publish_photo(version, page_id, token, promo["image_url"], message, cover_path)
            used_mode = "photo"
            print(f"OK GÖRSEL YAYINLANDI | post_id: {post_id}")

        if post_id:
            add_first_comment(version, post_id, token, comment)

        state_path.write_text(
            json.dumps(
                {
                    "last_slot": slot_key,
                    "post_id": post_id,
                    "mode": used_mode,
                    "product_id": promo["id"],
                    "variant": v_idx + 1,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        print(f"HATA ({e.code}): {err[:400]}")
        sys.exit(1)
    except Exception as e:
        print(f"HATA: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()