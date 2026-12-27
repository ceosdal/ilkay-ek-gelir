from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

TR_TZ = timezone(timedelta(hours=3))
OUT = Path("output/DAILY_FB_GROUP_PACK.md")

CATALOG = [
    {
        "target_groups": "E-Ticaret, KOBİ, Esnaf, Üretici ve İşletme Sahipleri Grupları",
        "product": "Excel & PDF Raporlama / Teklif Sistemi (899 TL)",
        "url": "https://www.shopier.com/54707116",
        "keyword": "TEKLİF",
        "angles": [
            (
                "Selamlar arkadaşlar, üretim veya e-ticaret yapanlar iyi bilir: her hafta müşterilere tek tek PDF teklif "
                "hazırlamak ve Excel'de kâr-zarar takibi yapmak ciddi zaman yiyor.\n\n"
                "Kendi düzenimiz için tek tıkla logolu PDF teklif çıkaran ve gelir-gideri otomatik hesaplayan sade bir sistem kurduk. "
                "Temel Excel bilen herkes 5 dakikada kullanabiliyor.\n\n"
                "Benzer derdi yaşayan ve incelemek isteyen varsa yoruma 'TEKLİF' yazsın, detayını özelden paylaşayım."
            ),
            (
                "Arkadaşlar merhaba, teklif hazırlarken en çok neyle vakit kaybediyorsunuz? (KDV hesabı, eski dosyadan kopyala-yapıştır, PDF düzenleme vb.)\n\n"
                "Biz bu süreci tek dosyada toplayıp tek tıkla temiz PDF çıkaran bir şablona çevirdik, haftalık iş yükü ciddi azaldı.\n\n"
                "Örneğini görmek isteyenler yoruma 'TEKLİF' bırakabilir, mesajdan ileteyim."
            ),
            (
                "Küçük işletme sahipleri için ufak bir tavsiye: müşteriye WhatsApp'tan düz yazı fiyat atmak yerine "
                "logolu, kalem kalem PDF teklif atmak dönüş oranını gözle görülür şekilde artırıyor.\n\n"
                "İsterseniz bizim kullandığımız otomatik PDF teklif + kâr-zarar takip dosyasını paylaşabilirim. "
                "İncelemek isteyen yoruma 'TEKLİF' yazsın."
            ),
        ],
        "dm_reply": (
            "Merhaba, ilginiz için teşekkürler! Bahsettiğim tek tıkla PDF teklif ve kâr-zarar takip sistemini "
            "Shopier üzerinden anında teslimat + Türkçe kurulum rehberiyle sunuyoruz (899 TL). "
            "İncelemek isterseniz bağlantı burada: https://www.shopier.com/54707116 — "
            "Kurulumda takıldığınız yer olursa buradan destek veriyorum."
        ),
    },
    {
        "target_groups": "Instagram Satış, Butik, Klinik, Güzellik Merkezi ve Hizmet Grupları",
        "product": "WhatsApp & DM Müşteri Karşılama Otomasyonu (699 TL)",
        "url": "https://www.shopier.com/54707115",
        "keyword": "DM",
        "angles": [
            (
                "Gece 23:00'te 'Fiyat nedir?' yazan müşteriye sabah döndüğünüzde siparişin kaçtığını yaşayan tek ben değilimdir herhalde :)\n\n"
                "Bunu çözmek için WhatsApp ve Instagram DM'den gelen sık soruları 7/24 karşılayan, müşteriyi sıcakken siparişe veya "
                "randevuya yönlendiren hazır bir kurulum şablonu hazırladık. Teknik bilgi gerektirmiyor.\n\n"
                "İşletmesinde hızlı dönüş almak isteyen varsa yoruma 'DM' yazabilir, örnek akışı göndereyim."
            ),
            (
                "Selamlar, DM ve WhatsApp'tan her gün aynı 'Kargo ne kadar?', 'Fiyat alabilir miyim?', 'Adres neresi?' sorularına "
                "tek tek yazmak yerine hazır karşılama akışı kullanan var mı?\n\n"
                "Biz işletmeler için dakikalar içinde kurulabilen bir karşılama ve müşteri takip paketi çıkardık. "
                "İncelemek isteyenler yoruma 'DM' yazabilir, detayını özelden atayım."
            ),
            (
                "Hizmet veya satış yapan işletmelerde ilk 5 dakikada dönüş almak gerçekten fark yaratıyor. "
                "Gece gelen mesajlar sabaha kaldığında müşteri başka yere çoktan yazmış oluyor.\n\n"
                "Kendi akışımızda kullandığımız 7/24 WhatsApp & DM karşılama şablonunu isteyenler yoruma 'DM' yazsın, paylaşayım."
            ),
        ],
        "dm_reply": (
            "Merhaba! WhatsApp & DM 7/24 Müşteri Karşılama ve Sipariş Takip paketimizin tüm detayları, "
            "hazır mesaj şablonları ve adım adım kurulum rehberi burada (699 TL, Shopier güvencesiyle anında teslimat): "
            "https://www.shopier.com/54707115 — Aklınıza takılan bir soru olursa yazabilirsiniz."
        ),
    },
    {
        "target_groups": "Girişimcilik, Sosyal Medya Yönetimi ve Küçük İşletme Grupları",
        "product": "7/24 Sosyal Medya İçerik Otomasyonu (499 TL)",
        "url": "https://www.shopier.com/54707114",
        "keyword": "İÇERİK",
        "angles": [
            (
                "Küçük işletmelerde en çok duyduğum cümle: 'İşlerden vakit bulup sosyal medyada ne paylaşacağımızı düşünemiyoruz.'\n\n"
                "Sektör bazlı 30 günlük hazır içerik takvimi + otomatik metin/görsel üretim akışı hazırladık. "
                "Ajansa her ay yüklü bütçe vermeden sayfayı aktif tutmak isteyenler için çok pratik oldu.\n\n"
                "İncelemek isteyen olursa yoruma 'İÇERİK' yazsın, özetini DM'den ileteyim."
            ),
            (
                "Arkadaşlar selamlar, işletme sayfanıza haftalık düzenli paylaşım üretmekte zorlanıyor musunuz?\n\n"
                "30 günlük kanca cümleleri, sektör şablonları ve hızlı paylaşım akışını tek pakette topladık. "
                "Detayını görmek isteyenler yoruma 'İÇERİK' bırakabilir, özelden paylaşayım."
            ),
            (
                "Sosyal medya ajansına bütçe ayırmak istemeyen esnaf ve KOBİ'ler için pratik bir not: "
                "düzenli içerik için her gün sıfırdan düşünmek yerine hazır 30 günlük şablon takvim kullanmak işi çok hızlandırıyor.\n\n"
                "Hazırladığımız sistemi incelemek isteyenler yoruma 'İÇERİK' yazsın, mesajdan ileteyim."
            ),
        ],
        "dm_reply": (
            "Selamlar! 7/24 Sosyal Medya İçerik ve Paylaşım Otomasyonu paketimizi buradan inceleyebilirsiniz "
            "(499 TL, anında dijital teslimat + Türkçe rehber): https://www.shopier.com/54707114 — Sorunuz olursa buradayım."
        ),
    },
]

OBJECTIONS = [
    (
        "Fiyat / Tek seferlik mi?",
        "Tek seferlik ödemedir, aylık abonelik yoktur. Shopier güvencesiyle ödeme sonrası dijital paket ve Türkçe kurulum rehberi anında iletilir.",
    ),
    (
        "Teknik bilgim yok, kurabilir miyim?",
        "Kodlama bilgisi gerekmez. Paket içinde adım adım Türkçe kurulum rehberi vardır; takıldığınız bir adım olursa mesaj üzerinden kurulum desteği veriyoruz.",
    ),
    (
        "Örnek / ekran görüntüsü görebilir miyim?",
        "Tabii! İlgili Shopier ürün bağlantısında tüm paket içeriği ve kapak detayları yer alıyor. İsterseniz kendi sektörünüze nasıl uyarlanacağını 2 cümlede özetleyebilirim.",
    ),
    (
        "Güvenilir mi / Nasıl teslim alıyorum?",
        "Tüm satışlar doğrudan Shopier üzerinden kartla güvenli şekilde yapılır. Ödeme onaylandığında dosyalar ve kurulum rehberi otomatik olarak teslim edilir.",
    ),
]


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(TR_TZ)
    day_idx = now.timetuple().tm_yday

    lines = [
        f"# Günlük Facebook Grup Satış Paketi ({now.strftime('%d.%m.%Y')})",
        "",
        "> Kullanım: Her gönderiyi günde en fazla 2-3 ilgili gruba kopyala-yapıştır yap. Grup gönderisine doğrudan link koyma; yorum yapanlara aşağıdaki DM cevabını ilet (spam riskini düşük tutar, dönüşümü artırır). Metinler her gün otomatik değişir.",
        "",
    ]
    for i, item in enumerate(CATALOG, 1):
        angle_idx = (day_idx + i) % len(item["angles"])
        post_text = item["angles"][angle_idx]
        lines.extend([
            f"## {i}. {item['product']} (Varyasyon {angle_idx + 1}/3)",
            f"- **Hedef Gruplar:** {item['target_groups']}",
            f"- **Yorum Anahtar Kelimesi:** `{item['keyword']}`",
            f"- **Shopier Linki:** {item['url']}",
            "",
            "**Gruba Atılacak İnsan Dili Mesaj:**",
            "```text",
            post_text,
            "```",
            "",
            "**Yorum Yapana Atılacak DM Kapanış Mesajı:**",
            "```text",
            item["dm_reply"],
            "```",
            "",
        ])

    lines.extend(["## Sık Gelen Sorulara Hazır Satış Cevapları", ""])
    for q, a in OBJECTIONS:
        lines.extend([f"**{q}**", "```text", a, "```", ""])

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[GroupPack] OK ({now.strftime('%d.%m.%Y')}) -> {OUT}")


if __name__ == "__main__":
    main()