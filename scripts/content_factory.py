import datetime
import json
import os
from pathlib import Path
import requests

TOPICS = [
    "ATS uyumlu CV'de en sik yapilan 3 hata",
    "Mulakatta 'kendinden bahset' sorusuna net cevap formulu",
    "Excel/Sheets ile haftada 3 saat kazandiran kisayol",
    "Yerel isletmelerin Google Haritalar'da kaybetdigi musteriler",
]

def generate_with_gemini(topic: str, api_key: str) -> str:
    models = [
        os.getenv("GEMINI_MODEL", "").strip(),
        "gemini-2.0-flash",
        "gemini-1.5-flash",
    ]
    models = [m for i, m in enumerate(models) if m and m not in models[:i]]

    prompt = (
        f"Konu: {topic}\n"
        "Turkce 30-45 saniyelik Reels/Shorts/TikTok senaryosu yaz. "
        "Ilk 3 saniye kanca, 3 maddelik govde, sonunda yildizdigitalstudio "
        "Shopier profiline yonlendiren tek cumle CTA ve 5 etiket ver."
    )

    last_err = None
    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        try:
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            last_err = exc
            print(f"[warn] model={model} basarisiz: {exc}")

    raise RuntimeError(f"Gemini modelleri basarisiz: {last_err}")

def main() -> None:
    today = datetime.date.today().isoformat()
    idx = datetime.date.today().toordinal() % len(TOPICS)
    topic = TOPICS[idx]
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    source = "fallback"
    script = (
        f"Kanca: {topic} yuzunden basvurulardan donus alamiyorsun.\n"
        "1) Unvan ve anahtar kelimeleri ilk satira koy.\n"
        "2) Gorev yerine metrik (%, saat, adet) yaz.\n"
        "3) Tek sayfa ve temiz hizalama kullan.\n"
        "CTA: Hazir sablonlar icin profildeki Shopier magazasina bak.\n"
        "#cv #kariyer #isyeri #linkedin #verimlilik"
    )

    if api_key:
        try:
            script = generate_with_gemini(topic, api_key)
            source = "gemini"
        except Exception as exc:
            print(f"[warn] fallback moduna gecildi: {exc}")

    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"content_{today}.json"
    payload = {"date": today, "source": source, "topic": topic, "script": script}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{source}] {out_file} yazildi.")

if __name__ == "__main__":
    main()