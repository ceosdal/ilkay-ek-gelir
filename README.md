# ilkay-ek-gelir

Bu repo, organik büyüme ve ek gelir üretimi için tasarlanmış ücretsiz bir otomasyon omurgasıdır.
Amaç; içerik üretmek, fırsat taramak, yerel işletmelere teklif taslakları hazırlamak ve günlük bir çalışma manifestosu üretmektir.

## Neler yapar?

- Günlük kısa video / sosyal içerik paketi üretir.
- RSS ve benzeri akışlardan fırsat başlıklarını toplar.
- CSV içindeki işletmeler için kişiselleştirilmiş teklif taslakları çıkarır.
- Her gün bir manifest, bir özet ve markdown çıktı üretir.
- Durumu `state/` altında saklayarak tekrarları azaltır.

## Çalışma modeli

1. `scripts/content_factory.py`
   - İçerik konusu seçer.
   - Gemini varsa yapılandırılmış içerik paketi üretir.
   - Yoksa güvenli fallback metin üretir.

2. `scripts/deals_digest.py`
   - `DEAL_FEEDS` çevre değişkeninden RSS akışlarını okur.
   - Fırsatları puanlar ve özetler.

3. `scripts/lead_outreach.py`
   - `data/leads.csv` dosyasından işletme satırlarını okur.
   - Her satır için teklif metni ve mesaj varyasyonları üretir.

4. `scripts/orchestrator.py`
   - Tüm akışı tek komuttan çalıştırır.
   - `output/manifest_YYYY-MM-DD.json` ve `output/daily_summary_YYYY-MM-DD.md` üretir.
   - `state/` altında son çalışmaları saklar.

## Kurulum

```bash
pip install -r requirements.txt
```

## Gerekli dosyalar

- `data/leads.csv` — işletme listesi
- `DEAL_FEEDS` — RSS adresleri, virgülle ayrılmış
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

## Çıktılar

- `output/content_YYYY-MM-DD.json`
- `output/deals_YYYY-MM-DD.json`
- `output/outreach_YYYY-MM-DD.json`
- `output/manifest_YYYY-MM-DD.json`
- `output/daily_summary_YYYY-MM-DD.md`

## Hedef mimari

Bu repo, tek bir hesapla çoklu gelir hattı kurmak için tasarlanmıştır:

- organik içerik büyümesi
- lead toplama
- hızlı teklif üretimi
- dijital ürün ve hizmet paketleme
- tekrar eden günlük çalışma döngüsü

## Not

Bu repo gönderim tarafını otomatikleştirebilir; ancak gerçek hesap bağlama, sekret ayarları ve platform izinleri kullanıcı tarafından tamamlanmalıdır.
