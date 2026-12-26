# ilkay-ek-gelir

Bu repo, organik büyüme ve ek gelir üretimi için tasarlanmış ücretsiz bir otomasyon omurgasıdır.  
Amaç; sosyal sinyalleri okumak, içerik üretmek, içerikleri farklı platformlara uyarlamak, fırsat ve lead taramak, inbox cevaplarını sınıflamak, approval kuyruğu oluşturmak, marka sesiyle uyum kontrolü yapmak, içerik review ve strateji katmanları üretmek, sağlık kontrolü yapmak, kampanya planı ve 7 günlük odak planı üretmek, günlük bildirim özeti oluşturmak ve günlük bir çalışma manifestosu üretmektir.

## Neler yapar?

- Günlük kısa video / sosyal içerik paketi üretir.
- İçeriği Instagram, TikTok, LinkedIn, X ve YouTube Shorts için uyarlayabilir.
- `brand_voice.py` ile marka sesi ve ton kuralları çıkarır.
- `content_review.py` ile içerik / marka sesi uyumu kontrol edilir.
- `campaign_planner.py` ile 7 günlük kampanya planı üretir.
- `strategy_report.py` ile yönetici özeti ve stratejik öneri üretir.
- RSS ve benzeri akışlardan sosyal sinyal ve fırsat başlıklarını toplar.
- CSV içindeki işletmeler için kişiselleştirilmiş teklif taslakları çıkarır.
- Gelen mesajları inbox mantığıyla sınıflandırır ve yanıt önerisi üretir.
- Onay bekleyen içerikleri approval kuyruğunda tutar.
- Yayın öncesi publish-ready paket oluşturur.
- Analitik üzerinden 7 günlük odak planı üretir.
- Günlük healthcheck ile eksik artefact’leri işaretler.
- Günlük bildirim özeti üretir ve Telegram’a göndermeyi dener.
- Günlük manifest, özet, analytics ve repurpose paketleri üretir.
- Durumu `state/` altında saklayarak tekrarları azaltır.

## Çalışma modeli

1. `scripts/brand_registry.py`
   - Çok markalı çalışma için `data/brands.csv` dosyasını okur.
   - Aktif marka(lar)ı ayıklar.

2. `scripts/brand_voice.py`
   - `data/brands.csv` içinden marka sesi ve ton kuralları çıkarır.
   - `output/brand_voice_YYYY-MM-DD.json` üretir.

3. `scripts/social_signals.py`
   - `TREND_FEEDS`, `SOCIAL_FEEDS` veya `DEAL_FEEDS` üzerinden sinyal toplar.
   - Anahtar kelimelere göre skor üretir.
   - En iyi sinyalleri `state/signals.json` içine kaydeder.

4. `scripts/content_factory.py`
   - İçerik konusu seçer.
   - Gemini varsa yapılandırılmış içerik paketi üretir.
   - Yoksa güvenli fallback metin üretir.
   - Platform varyantlarını da hazırlar.

5. `scripts/content_review.py`
   - İçerik ile marka sesi uyumunu kontrol eder.
   - Review skoru ve öneriler üretir.

6. `scripts/repurpose_engine.py`
   - İçeriği carousel, email, thread, story, thumbnail gibi formatlara dönüştürür.

7. `scripts/scheduler.py`
   - İçeriği platform bazında zamanlar.
   - Best-time-to-post mantığıyla yayın planı çıkarır.

8. `scripts/publisher.py`
   - Schedule + platform varyantlarını birleştirir.
   - Yayına hazır paket üretir.

9. `scripts/campaign_planner.py`
   - 7 günlük kampanya akışı üretir.
   - Platform, format, goal ve KPI eşlemesi yapar.

10. `scripts/deals_digest.py`
    - `DEAL_FEEDS` çevre değişkeninden RSS akışlarını okur.
    - Fırsatları puanlar ve özetler.

11. `scripts/lead_outreach.py`
    - `data/leads.csv` dosyasından işletme satırlarını okur.
    - Her satır için teklif metni ve mesaj varyasyonları üretir.

12. `scripts/inbox.py`
    - `data/inbox_messages.csv` veya `state/inbox_incoming.json` içeriğini sınıflar.
    - Cevap önerisi üretir.

13. `scripts/approval_queue.py`
    - Yayına hazır öğeleri onay kuyruğunda tutar.
    - Pending / approved / rejected görünümü üretir.

14. `scripts/analytics.py`
    - Son koşuları, konu tekrarlarını, lead ve fırsat yoğunluğunu analiz eder.
    - Hangi yöne odaklanılması gerektiğini özetler.

15. `scripts/focus_planner.py`
    - Analytics ve manifest üzerinden 7 günlük odak planı üretir.

16. `scripts/healthcheck.py`
    - Üretilen artefact’lerin varlığını ve temel şemasını doğrular.

17. `scripts/strategy_report.py`
    - Manifest, brand voice, review ve campaign plan üzerinden stratejik yönetici özeti üretir.

18. `scripts/notifier.py`
    - Günün kısa özetini üretir.
    - Telegram secret varsa mesaj gönderir; yoksa yerel dosya bırakır.

19. `scripts/validate_pipeline.py`
    - Üretilen artefact’lerin varlığını ve temel şemasını doğrular.

20. `scripts/orchestrator.py`
    - Tüm akışı tek komuttan çalıştırır.
    - `output/manifest_YYYY-MM-DD.json` ve `output/daily_summary_YYYY-MM-DD.md` üretir.
    - `state/` altında son çalışmaları, sinyalleri, lead’leri, inbox kayıtlarını ve plan geçmişini saklar.

## Kurulum

```bash
pip install -r requirements.txt
```

## Gerekli dosyalar

- `data/leads.csv` — işletme listesi
- `data/brands.csv` — çok marka çalışması için marka listesi
- `data/inbox_messages.csv` — örnek inbox mesajları
- `DEAL_FEEDS` — RSS adresleri, virgülle ayrılmış
- `SOCIAL_FEEDS` / `TREND_FEEDS` — sinyal akışları
- `TREND_KEYWORDS` — opsiyonel anahtar kelime listesi
- `GEMINI_API_KEY` — varsa içerik motoru daha güçlü çalışır
- `GEMINI_MODEL` — opsiyonel model adı
- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` — opsiyonel bildirim

## Örnek leads CSV

Başlıklar şöyle olmalı:

```csv
isletme_adi,sektor,ilce,eksik,iletisim
```

## Manuel çalıştırma

```bash
python scripts/orchestrator.py
```

## Doğrulama ve test

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/validate_pipeline.py --date 2026-12-26
python scripts/healthcheck.py --date 2026-12-26
```

## Çıktılar

- `output/brand_voice_YYYY-MM-DD.json`
- `output/content_review_YYYY-MM-DD.json`
- `output/campaign_plan_YYYY-MM-DD.json`
- `output/strategy_report_YYYY-MM-DD.json`
- `output/signals_YYYY-MM-DD.json`
- `output/content_YYYY-MM-DD.json`
- `output/repurpose_YYYY-MM-DD.json`
- `output/schedule_YYYY-MM-DD.json`
- `output/publish_plan_YYYY-MM-DD.json`
- `output/deals_YYYY-MM-DD.json`
- `output/outreach_YYYY-MM-DD.json`
- `output/inbox_YYYY-MM-DD.json`
- `output/approval_queue_YYYY-MM-DD.json`
- `output/analytics_YYYY-MM-DD.json`
- `output/focus_plan_YYYY-MM-DD.json`
- `output/healthcheck_YYYY-MM-DD.json`
- `output/notify_YYYY-MM-DD.txt`
- `output/notify_YYYY-MM-DD.md`
- `output/manifest_YYYY-MM-DD.json`
- `output/daily_summary_YYYY-MM-DD.md`

## CI

Repo, `.github/workflows/ci.yml` ile otomatik test, pipeline doğrulaması ve healthcheck çalıştırır.

## Hedef mimari

Bu repo, tek bir hesapla çoklu gelir hattı kurmak için tasarlanmıştır:

- organik içerik büyümesi
- lead toplama
- hızlı teklif üretimi
- trend/sinyal analizi
- marka sesi tutarlılığı
- içerik review ve kalite kontrol
- campaign plan ve strateji raporu
- inbox yanıt sınıflandırması
- içerik repurpose ve platform adaptasyonu
- approval workflow
- publish-ready paketleme
- günlük sağlık kontrolü
- günlük bildirim özeti
- 7 günlük odak planı
- dijital ürün ve hizmet paketleme
- tekrar eden günlük çalışma döngüsü

## Not

Bu repo gönderim tarafını otomatikleştirebilir; ancak gerçek hesap bağlama, sekret ayarları ve platform izinleri kullanıcı tarafından tamamlanmalıdır.
