from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path

TR_TZ = timezone(timedelta(hours=3))
OUT = Path("output/DAILY_FB_GROUP_PACK.md")

POSTS = [
    {
        "target_groups": "E-Ticaret, KOBI, Esnaf ve Isletme Sahipleri Gruplari",
        "product": "Excel & PDF Raporlama / Teklif Sistemi (899 TL)",
        "url": "https://www.shopier.com/54707116",
        "post_text": (
            "Selamlar arkadaslar, uretim veya e-ticaret yapanlar iyi bilir: her hafta musterilere tek tek PDF teklif hazirlamak "
            "ve Excel'de kar-zarar takibi yapmak ciddi zaman yiyor.\n\n"
            "Kendi isletmemiz icin tek tikla logolu PDF teklif cikaran ve gelir-gideri otomatik hesaplayan basit bir sistem kurduk. "
            "Excel bilen herkesin 5 dakikada kullanabilecegi bir yapi oldu.\n\n"
            "Benzer derdi yasayan ve incelemek isteyen varsa yoruma 'TEKLIF' yazsin, detayini ozelden paylasayim."
        ),
        "dm_reply": (
            "Merhaba, ilginiz icin tesekkurler! Bahsettigim tek tikla PDF teklif ve kar-zarar takip sistemini "
            "Shopier uzerinden aninda teslimat + Turkce kurulum rehberiyle sunuyoruz (899 TL). "
            "Incelemek isterseniz link burada: https://www.shopier.com/54707116 — Kurulumda takildiginiz yer olursa buradan destek veriyorum."
        ),
    },
    {
        "target_groups": "Instagram Satis, Butik, Klinik, Guzellik Merkezi ve Hizmet Gruplari",
        "product": "WhatsApp & DM Musteri Karsilama Otomasyonu (699 TL)",
        "url": "https://www.shopier.com/54707115",
        "post_text": (
            "Gece 23:00'te 'Fiyat nedir?' yazan musteriye sabah dondugunuzde siparisin kactigini yasayan tek ben degilimdir herhalde :)\n\n"
            "Bunu cozmek icin WhatsApp ve Instagram DM'den gelen sik sorulan sorulari 7/24 karsilayan, musteriyi sicakken siparise/randevuya "
            "yonlendiren hazir bir kurulum sablonu hazirladik. Teknik bilgi gerektirmiyor.\n\n"
            "Isletmesinde hizli donus almak isteyen varsa yoruma 'DM' yazabilir, ornek akisi gondereyim."
        ),
        "dm_reply": (
            "Merhaba! WhatsApp & DM 7/24 Musteri Karsilama ve Siparis Takip paketimizin tum detaylari, "
            "hazir mesaj sablonlari ve adim adim kurulum rehberi burada (699 TL, Shopier guvencesiyle aninda teslimat): "
            "https://www.shopier.com/54707115 — Aklina takilan bir sey olursa yazabilirsin."
        ),
    },
    {
        "target_groups": "Girisimcilik, Sosyal Medya Yonetimi ve Kucuk Isletme Gruplari",
        "product": "7/24 Sosyal Medya Icerik Otomasyonu (499 TL)",
        "url": "https://www.shopier.com/54707114",
        "post_text": (
            "Kucuk isletmelerde en cok duydugum cumle: 'Islerden vakit bulup sosyal medyada ne paylasacagimizi dusunemiyoruz.'\n\n"
            "Sektor bazli 30 gunluk hazir icerik takvimi + otomatik metin/gorsel uretim akisi hazirladik. "
            "Ajansa her ay yuklu butce vermeden sayfayi aktif tutmak isteyenler icin cok pratik oldu.\n\n"
            "Incelemek isteyen olursa yoruma 'ICERIK' yazsin, ozetini DM'den ileteyim."
        ),
        "dm_reply": (
            "Selamlar! 7/24 Sosyal Medya Icerik ve Paylasim Otomasyonu paketimizi buradan inceleyebilirsin "
            "(499 TL, aninda dijital teslimat + Turkce rehber): https://www.shopier.com/54707114 — Sorun olursa buradayim."
        ),
    },
]

def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(TR_TZ)
    lines = [
        f"# Gunluk Facebook Grup Satis Paketi ({now.strftime('%d.%m.%Y %H:%M TR')})",
        "",
        "> Kural: Her gonderiyi gunde en fazla 2-3 ilgili gruba kopyala-yapistir yap. Direkt link koyma; yorum yapanlara asagidaki DM cevabini at (sifir ban riski, yuksek satis).",
        "",
    ]
    for i, p in enumerate(POSTS, 1):
        lines.extend([
            f"## {i}. {p['product']}",
            f"- **Hedef Gruplar:** {p['target_groups']}",
            f"- **Shopier Linki:** {p['url']}",
            "",
            "**Gruba Atilacak Insan Dili Mesaj:**",
            "```text",
            p["post_text"],
            "```",
            "",
            "**Yorum Yapana Atilacak DM Kapanis Mesaji:**",
            "```text",
            p["dm_reply"],
            "```",
            "",
        ])
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[GroupPack] OK -> {OUT}")

if __name__ == "__main__":
    main()
