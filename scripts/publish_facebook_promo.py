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

# Gunde 5 ideal paylasim saati (TR saati)
TARGET_HOURS = {9, 12, 15, 18, 21}
# Yuksek organik erisim icin bu saatlerde MP4 video/Reels paylasilir
VIDEO_HOURS = {12, 18}

PROMOS = [
    {
        "id": "54707114",
        "slug": "sosyal-medya",
        "url": "https://www.shopier.com/54707114",
        "title": "7/24 Sosyal Medya İçerik Otomasyonu",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/sosyal-medya.png",
        "message": (
            "Esnaf ve KOBİ'ler için en büyük zaman kaybı: 'Bugün ne paylaşacağız?'\n\n"
            "Sosyal medyada düzenli içerik üretemeyen işletmeler her gün potansiyel müşteri kaybediyor.\n\n"
            "Yıldız Dijital Stüdyo 7/24 Sosyal Medya Otomasyonu ile:\n"
            "• 30 günlük hazır sektör bazlı içerik takvimi ve kanca şablonları\n"
            "• Otomatik metin, hashtag ve görsel üretim akışı\n"
            "• Teknik bilgi gerektirmeyen Türkçe kurulum rehberi\n\n"
            "Anında dijital teslimat. İncelemek için Shopier linki ilk yorumda!"
        ),
        "comment": "7/24 Sosyal Medya İçerik ve Paylaşım Otomasyonu (499 TL — Shopier Güvencesiyle): https://www.shopier.com/54707114",
    },
    {
        "id": "54707115",
        "slug": "whatsapp-dm",
        "url": "https://www.shopier.com/54707115",
        "title": "WhatsApp & DM Müşteri Karşılama Otomasyonu",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/whatsapp-dm.png",
        "message": (
            "Gece 23:00'te 'Fiyat nedir?' yazan müşteriye sabah döndüğünüzde o satış çoğu zaman kaçmış oluyor.\n\n"
            "Hızlı yanıt veren işletme kazanır. WhatsApp ve DM Müşteri Karşılama / Sipariş Takip Otomasyonu ile:\n"
            "• 7/24 otomatik hoş geldiniz ve SSS yanıt akışı\n"
            "• Sıcak müşteriyi randevu veya siparişe yönlendiren hazır mesaj şablonları\n"
            "• Müşteri kayıt ve takip tablosu entegrasyonu\n\n"
            "Detaylar ve anında dijital teslimat linki ilk yorumda!"
        ),
        "comment": "WhatsApp ve DM Müşteri Karşılama / Sipariş Takip Otomasyonu (699 TL — Shopier): https://www.shopier.com/54707115",
    },
    {
        "id": "54707116",
        "slug": "raporlama-teklif",
        "url": "https://www.shopier.com/54707116",
        "title": "Excel & PDF Otomatik Raporlama ve Teklif Sistemi",
        "image_url": "https://raw.githubusercontent.com/ceosdal/ilkay-ek-gelir/main/output/shopier_covers/raporlama-teklif.png",
        "message": (
            "Her hafta saatlerce Excel tablosu doldurup müşterilere tek tek PDF teklif hazırlamak zorunda değilsiniz.\n\n"
            "KOBİ'ler, üreticiler ve e-ticaret satıcıları için hazırladığımız sistemle:\n"
            "• Tek tıkla profesyonel PDF teklif ve satış özeti\n"
            "• Gelir-gider, kâr marjı ve sipariş takip dashboard şablonu\n"
            "• Kendi logonuzla kolay özelleştirme rehberi\n\n"
            "İncelemek ve anında teslim almak için Shopier linki ilk yorumda!"
        ),
        "comment": "KOBİ ve E-Ticaret Otomatik Raporlama / Teklif Sistemi (899 TL — Shopier): https://www.shopier.com/54707116",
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


def publish_video(version: str, page_id: str, token: str, promo: dict, video_path: Path) -> str | None:
    url = f"https://graph-video.facebook.com/{version}/{page_id}/videos"
    res = post_multipart(
        url=url,
        fields={
            "title": promo["title"],
            "description": promo["message"],
            "access_token": token,
        },
        file_field="source",
        file_path=video_path,
        content_type="video/mp4",
        timeout=120,
    )
    return res.get("post_id") or res.get("id")


def publish_photo(version: str, page_id: str, token: str, promo: dict, cover_path: Path) -> str | None:
    url = f"https://graph.facebook.com/{version}/{page_id}/photos"
    if cover_path.exists():
        res = post_multipart(
            url=url,
            fields={"caption": promo["message"], "access_token": token},
            file_field="source",
            file_path=cover_path,
            content_type="image/png",
            timeout=60,
        )
    else:
        res = post_form(
            url,
            {
                "url": promo["image_url"],
                "caption": promo["message"],
                "access_token": token,
            },
        )
    return res.get("post_id") or res.get("id")


def add_first_comment(version: str, post_id: str, token: str, message: str) -> None:
    comment_url = f"https://graph.facebook.com/{version}/{post_id}/comments"
    for attempt in range(2):
        try:
            res = post_form(comment_url, {"message": message, "access_token": token})
            print(f"OK ILK YORUM EKLENDI | comment_id: {res.get('id')}")
            return
        except Exception as exc:
            if attempt == 0:
                time.sleep(5)
            else:
                print(f"UYARI: Ilk yorum eklenemedi (ana gonderi yayinda): {exc}")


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
            print(f"SKIP: Simdi TR {now_tr.strftime('%H:%M')} - hedef paylasim saatleri: {sorted(TARGET_HOURS)}")
            return
        if last_slot == slot_key:
            print(f"SKIP: Bu saat diliminde ({slot_key}) zaten paylasim yapildi.")
            return

    page_id = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    version = os.getenv("FACEBOOK_GRAPH_VERSION", "v20.0").strip() or "v20.0"

    if not page_id or not token:
        print("HATA: FACEBOOK_PAGE_ID veya FACEBOOK_PAGE_ACCESS_TOKEN eksik.")
        sys.exit(1)

    idx = (now_tr.timetuple().tm_yday * 5 + now_tr.hour) % len(PROMOS)
    promo = PROMOS[idx]
    cover_path = Path("output/shopier_covers") / f"{promo['slug']}.png"
    video_path = Path("output/shopier_reels") / f"{promo['slug']}.mp4"
    want_video = (now_tr.hour in VIDEO_HOURS) or (force and last_mode != "video")

    print(f"Secilen urun [{idx + 1}/3]: {promo['id']} ({promo['slug']}) | hedef={'video' if want_video else 'photo'}")

    post_id: str | None = None
    used_mode = "photo"
    try:
        if want_video and video_path.exists():
            try:
                post_id = publish_video(version, page_id, token, promo, video_path)
                used_mode = "video"
                print(f"OK VIDEO YAYINLANDI | post_id: {post_id}")
            except Exception as v_exc:
                print(f"UYARI: Video yuklemesi basarisiz, gorsel yayinina dusuluyor: {v_exc}")

        if not post_id:
            post_id = publish_photo(version, page_id, token, promo, cover_path)
            used_mode = "photo"
            print(f"OK GORSEL YAYINLANDI | post_id: {post_id}")

        if post_id:
            add_first_comment(version, post_id, token, promo["comment"])

        state_path.write_text(
            json.dumps(
                {
                    "last_slot": slot_key,
                    "post_id": post_id,
                    "mode": used_mode,
                    "product_id": promo["id"],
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
