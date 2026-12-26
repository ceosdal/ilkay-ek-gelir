# Kurulum Rehberi

Bu repo, ücretsiz API katmanları ve yerel render araçlarıyla çalışacak şekilde tasarlandı. Aşağıdaki adımlar ile sistemi kısa sürede canlıya alabilirsin.

## 1) Gerekli ortamı hazırla

- Python 3.11 kurulu olsun.
- `ffmpeg` sistemde kurulu olsun.
- GitHub Actions kullanacaksan repo secrets alanına API anahtarlarını ekle.

Yerelde çalıştıracaksan:

```bash
pip install -r requirements.txt
python -m playwright install --with-deps chromium
```

## 2) `.env.example` dosyasını kopyala

```bash
cp .env.example .env
```

Aşağıdaki alanları doldur:

- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `OPENROUTER_API_KEY`
- `FACEBOOK_PAGE_ID`
- `FACEBOOK_PAGE_ACCESS_TOKEN`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `SHOPIER_PRODUCT_URL`

İsteğe bağlı alanlar:

- `OLLAMA_HOST`
- `OLLAMA_MODEL`
- `DEAL_FEEDS`
- `SOCIAL_FEEDS`
- `TREND_FEEDS`
- `TREND_KEYWORDS`

## 3) Shopier ürününü bağla

Shopier tarafında dijital ürün linkini oluştur ve şu alanlara koy:

- `SHOPIER_PRODUCT_URL`
- `SHOPIER_PRODUCT_NAME`
- `SHOPIER_PRODUCT_PRICE_TL`
- `SHOPIER_PRODUCT_CATEGORY`
- `SHOPIER_PRODUCT_TARGET`

Bu link, içeriklerde soft-sell köprüsü olarak kullanılır.

## 4) Facebook sayfasını bağla

Facebook Graph API ile sayfa yayını için şu değerleri gir:

- `FACEBOOK_PAGE_ID`
- `FACEBOOK_PAGE_ACCESS_TOKEN`
- `FACEBOOK_GRAPH_VERSION`

Token yoksa sistem dry-run modunda çalışır ve ne yapacağını loglar.

## 5) LLM anahtarlarını ekle

Öncelik sırası:

1. Gemini Free
2. Groq Free
3. OpenRouter Free
4. Yerel Ollama (opsiyonel)

Yani en az birini girmen yeterli. Hepsi yoksa sistem yine dry-run ile akış üretir.

## 6) Yerel test çalıştır

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/run_full_stack.py
python scripts/validate_pipeline.py --date $(date -u +%F)
python scripts/healthcheck.py --date $(date -u +%F)
```

## 7) Çıktılar nereye gider

- `output/manifest_YYYY-MM-DD.json`
- `output/daily_summary_YYYY-MM-DD.md`
- `output/ready_to_publish/YYYY-MM-DD/`
- `output/quarantine/YYYY-MM-DD/`
- `output/social_publisher/`
- `output/community_closer/`
- `output/video_assets/`
- `output/media_assets/`

## 8) GitHub Actions secret listesi

Repo settings > Secrets and variables > Actions bölümüne şunları ekle:

- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `GROQ_API_KEY`
- `GROQ_MODEL`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `OPENROUTER_REFERER`
- `OPENROUTER_TITLE`
- `FACEBOOK_PAGE_ID`
- `FACEBOOK_PAGE_ACCESS_TOKEN`
- `FACEBOOK_GRAPH_VERSION`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

## 9) Hızlı canlıya alma akışı

1. `.env.example` dosyasını doldur.
2. `requirements.txt` kur.
3. `playwright` browser kurulumunu yap.
4. `python scripts/run_full_stack.py` çalıştır.
5. `output/manifest_YYYY-MM-DD.json` dosyasını kontrol et.
6. `ready_to_publish` klasöründeki paketleri yayınla.
7. GitHub Actions cron akışını aç.

## 10) Güvenli çalışma notu

- Token yoksa sistem yayınlamayı kırmaz, dry-run üretir.
- `ffmpeg` yoksa video motoru render yerine fallback rapor yazar.
- Facebook, Instagram, TikTok, LinkedIn, X ve YouTube Shorts için adapter yapısı var; gerçek yayın için ilgili API izinleri gerekir.
