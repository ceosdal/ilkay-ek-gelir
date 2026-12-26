# ilkay-ek-gelir

Bu repo, organik büyüme ve ek gelir üretimi için tasarlanmış ücretsiz bir otomasyon omurgasıdır. Amaç; sosyal sinyalleri okumak, içerik üretmek, içerikleri farklı platformlara uyarlamak, fırsat ve lead taramak, inbox cevaplarını sınıflamak, approval kuyruğu oluşturmak, marka sesiyle uyum kontrolü yapmak, içerik review ve strateji katmanları üretmek, ürün ve gelir optimizasyonu yapmak, öğrenme döngüsü kurmak, sağlık kontrolü yapmak, kampanya planı ve 7 günlük odak planı üretmek, günlük bildirim özeti oluşturmak ve günlük bir çalışma manifestosu üretmektir.

## Ana çalıştırıcı

Yeni tam kapsamlı akış için önerilen giriş noktası:

```bash
python scripts/run_full_stack.py
```

## Neler yapar?

- Günlük kısa video / sosyal içerik paketi üretir.
- İçeriği Instagram, TikTok, LinkedIn, X ve YouTube Shorts için uyarlayabilir.
- `brand_voice.py` ile marka sesi ve ton kuralları çıkarır.
- `content_review.py` ile içerik / marka sesi uyumu kontrol edilir.
- `campaign_planner.py` ile 7 günlük kampanya planı üretir.
- `product_factory.py` ile ürün ve paket fikirleri üretir.
- `revenue_optimizer.py` ile günlük gelir odağını belirler.
- `learning_loop.py` ile öğrenme notları ve deneyler üretir.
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

## Çıktılar

- `output/brand_voice_YYYY-MM-DD.json`
- `output/content_review_YYYY-MM-DD.json`
- `output/campaign_plan_YYYY-MM-DD.json`
- `output/product_factory_YYYY-MM-DD.json`
- `output/revenue_optimizer_YYYY-MM-DD.json`
- `output/learning_loop_YYYY-MM-DD.json`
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

## Doğrulama

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/validate_pipeline.py --date 2026-12-26
python scripts/healthcheck.py --date 2026-12-26
```

## CI

Repo, `.github/workflows/ci.yml` ile otomatik test, pipeline doğrulaması ve healthcheck çalıştırır.

## Gerekli secretlar

- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `DEAL_FEEDS`
- `TREND_KEYWORDS`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

## Not

Bu repo gönderim tarafını otomatikleştirebilir; ancak gerçek hesap bağlama, sekret ayarları ve platform izinleri kullanıcı tarafından tamamlanmalıdır.
