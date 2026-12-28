from __future__ import annotations

import asyncio
import contextlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import wave
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name, default) or "").strip()


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg hatasi: {(proc.stderr or proc.stdout or '')[-1000:]}")


def _ffprobe_dur(path: Path) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True, capture_output=True, check=False,
    )
    try:
        return max(0.0, float((proc.stdout or "0").strip()))
    except Exception:
        return 0.0


def _rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    v = hex_color.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), alpha


def _resample() -> int:
    return getattr(Image, "Resampling", Image).LANCZOS


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _measure(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, spacing: int = 8) -> tuple[int, int]:
    bb = draw.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align="left")
    return bb[2] - bb[0], bb[3] - bb[1]


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> str:
    words = " ".join(str(text or "").split()).split(" ")
    lines, cur = [], ""
    for w in words:
        if not w:
            continue
        cand = w if not cur else f"{cur} {w}"
        if _measure(draw, cand, font)[0] <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_w: int, max_h: int, start: int, min_size: int, bold: bool = False, spacing: int = 8):
    size = start
    while size >= min_size:
        f = _load_font(size, bold=bold)
        wr = _wrap(draw, text, f, max_w)
        w, h = _measure(draw, wr, f, spacing=spacing)
        if w <= max_w and h <= max_h:
            return f, wr
        size -= 2
    f = _load_font(min_size, bold=bold)
    return f, _wrap(draw, text, f, max_w)


@dataclass(slots=True)
class Scene:
    index: int
    mood: str
    kpi_badge: str
    voiceover: str
    visual_hint: str


@dataclass(slots=True)
class EpisodePack:
    day_num: int
    slug: str
    title: str
    hook: str
    metric: str
    roi: str
    problem: str
    solution: str
    steps: list[str]
    hashtags: list[str]
    scenes: list[Scene]


EPISODES: list[dict[str, Any]] = [
    {
        "title": "7/24 WhatsApp ve DM Satış Botu",
        "hook": "Sıfırdan 14 günde AI otomasyon stüdyomu kuruyorum — Gün {day}.",
        "metric": "3 Saniyede Yanıt",
        "roi": "Gece gelen müşteri kaybını sıfırlar",
        "problem": "Gece veya yoğun saatte yazan müşteriye geç dönüldüğü için satış rakiplere kaçıyor.",
        "solution": "WhatsApp ve DM mesajlarını 7/24 karşılayıp otomatik randevu alan AI asistan.",
        "steps": ["Müşteri DM veya WhatsApp'tan yazar", "AI asistan soruyu yanıtlayıp fiyat verir", "Randevu takvime otomatik işlenir"],
        "hashtags": ["#yapayzeka", "#otomasyon", "#girişimcilik", "#kobi", "#işotomasyonu"],
        "scenes": [
            ("crisis", "GÜN {day} • BUILD IN PUBLIC", "Sıfırdan on dört günde kendi yapay zeka otomasyon stüdyomu kuruyorum. Gün {day}.", "working late night laptop"),
            ("tension", "KAYIP: %60 MÜŞTERİ", "Bir işletmeye gece yazan müşteriye sabah dönüldüğünde satış çoktan rakibe gitmiş oluyor.", "smartphone message office"),
            ("solution", "3 SANİYEDE CANLI YANIT", "Bugün Yıldız Digital Studio'da WhatsApp ve DM'den 7/24 satış kapatan AI asistanı tamamladım.", "coding software screen"),
            ("cta", "YORUMA OTOMASYON YAZ", "Kendi işletmen için canlı demo görmek istiyorsan yoruma OTOMASYON yaz, DM'den ileteyim.", "business handshake office"),
        ],
    },
    {
        "title": "Fatura ve Teklif PDF → Excel Otomasyonu",
        "hook": "4 saatlik manuel fatura girişini 12 saniyeye indiren sistemi kurdum.",
        "metric": "12 Saniye / 100 Belge",
        "roi": "Aylık 80+ saat muhasebe mesaisi kurtarır",
        "problem": "Ekipler her gün yüzlerce PDF fatura ve teklifi tek tek Excel'e kopyalayıp hata yapıyor.",
        "solution": "Gelen PDF belgeleri saniyeler içinde okuyup Excel ve CRM'e hatasız aktaran otonom akış.",
        "steps": ["Fatura veya teklif PDF sisteme düşer", "AI tüm satır ve tutarları hatasız okur", "Excel ve CRM tablosu anında güncellenir"],
        "hashtags": ["#yapayzeka", "#otomasyon", "#dijitaldönüşüm", "#kobi", "#girişimcilik"],
        "scenes": [
            ("crisis", "GÜN {day} • 4 SAAT → 12 SN", "Sıfırdan AI otomasyon stüdyosu kuruyorum, Gün {day}. Bugün dört saatlik işi on iki saniyeye indirdim.", "spreadsheet computer office"),
            ("tension", "MANUEL HATA RİSKİ", "Şirketler hâlâ yüzlerce PDF faturayı ve teklifi tek tek Excel'e elle geçirip saatlerce zaman kaybediyor.", "business documents desk"),
            ("solution", "SIFIR HATA • OTONOM AKIŞ", "Kurduğum sistem gelen her belgeyi saniyeler içinde okuyup tabloya ve CRM'e hatasız işliyor.", "data analytics screen"),
            ("cta", "YORUMA OTOMASYON YAZ", "Bu otomasyonu kendi şirketinde test etmek için yoruma OTOMASYON yaz, detayları DM'den atayım.", "modern glass office"),
        ],
    },
    {
        "title": "Otonom Sosyal Medya İçerik Fabrikası",
        "hook": "Tek kişiyle günde 10 profesyonel içerik üreten otonom sistemi kurdum.",
        "metric": "7/24 Otonom Üretim",
        "roi": "Ajans maliyetini %85 düşürür",
        "problem": "İşletmeler her gün düzenli video ve post üretemediği için sosyal medyada görünmez kalıyor.",
        "solution": "Trendleri tarayıp sesli video, post ve story üreterek otomatik paylaşan AI içerik motoru.",
        "steps": ["Sistem sektör trendlerini tarar", "Sesli video ve editoryal post üretir", "En doğru saatte otomatik yayınlar"],
        "hashtags": ["#yapayzeka", "#dijitalpazarlama", "#otomasyon", "#girişimcilik", "#sosyalmedya"],
        "scenes": [
            ("crisis", "GÜN {day} • OTONOM AJANS", "Sıfırdan AI otomasyon stüdyomu kuruyorum, Gün {day}. Bugün kendi kendini yöneten içerik motorunu yayına aldım.", "video editing laptop"),
            ("tension", "GÖRÜNMEZ MARKALAR", "Çoğu işletme düzenli içerik üretemediği için rakiplerinin gerisinde kalıp müşteri kaybediyor.", "stressed office desk"),
            ("solution", "7/24 VİDEO + POST + STORY", "Yıldız Digital Studio altyapısıyla sistem her gün sıfırdan video ve post üretip otomatik paylaşıyor.", "artificial intelligence data"),
            ("cta", "YORUMA OTOMASYON YAZ", "Markan için 7/24 çalışan içerik sistemi kurmak istersen yoruma OTOMASYON yaz, DM'den konuşalım.", "confident executive office"),
        ],
    },
    {
        "title": "Otomatik Müşteri Bulma ve Teklif Takibi",
        "hook": "Unutulan her teklif cebinden çıkan paradır. Takibi AI'a devrettim.",
        "metric": "+%42 Dönüşüm Artışı",
        "roi": "Hiçbir potansiyel müşteri soğumaz",
        "problem": "Teklif gönderilen müşteriler yoğunluktan geri aranmadığı için satış fırsatları çöp oluyor.",
        "solution": "Teklif sonrası müşteriyi doğru zamanda nazikçe takip edip toplantı bağlayan AI satış akışı.",
        "steps": ["Potansiyel müşteri sisteme girer", "Kişiselleştirilmiş teklif anında gider", "AI 48 saat sonra otomatik takip eder"],
        "hashtags": ["#yapayzeka", "#satış", "#otomasyon", "#girişimcilik", "#işotomasyonu"],
        "scenes": [
            ("crisis", "GÜN {day} • SATIŞ OTOMASYONU", "Sıfırdan AI otomasyon stüdyosu kuruyorum, Gün {day}. Bugün en çok para kazandıran takip sistemini bitirdim.", "business meeting office"),
            ("tension", "UNUTULAN TEKLİFLER", "KOBİ'lerin en büyük gelir kaybı teklif attıkları müşteriyi yoğunluktan bir daha takip etmemeleridir.", "finance calculator desk"),
            ("solution", "OTOMATİK TAKİP & RANDEVU", "Kurduğum otomasyon her teklifi takip ediyor, sıcak müşteriyi anında satış ekibinin önüne düşürüyor.", "data analytics laptop"),
            ("cta", "YORUMA OTOMASYON YAZ", "Satış ekibine 7/24 çalışan bir takip motoru eklemek için yoruma OTOMASYON yaz, DM'den ileteyim.", "business handshake"),
        ],
    },
    {
        "title": "Google Yorum ve Müşteri Destek AI Botu",
        "hook": "Klinik ve yerel işletmeler için 5 yıldız getiren AI sistemini kurdum.",
        "metric": "2 Dakikada Çözüm",
        "roi": "Marka güvenini ve Google sıralamasını artırır",
        "problem": "Cevapsız kalan sorular ve yönetilmeyen müşteri geri bildirimleri yeni müşteriyi kaçırıyor.",
        "solution": "Müşteri sorularını anında çözen ve memnun müşteriden otomatik Google yorumu isteyen sistem.",
        "steps": ["Hizmet sonrası müşteri memnuniyeti ölçülür", "Memnun müşteriye tek tık yorum linki gider", "Tüm yorumlar profesyonelce yanıtlanır"],
        "hashtags": ["#yapayzeka", "#otomasyon", "#kobi", "#müşterideneyimi", "#girişimcilik"],
        "scenes": [
            ("crisis", "GÜN {day} • İTİBAR OTOMASYONU", "Sıfırdan AI otomasyon stüdyosu kuruyorum, Gün {day}. Bugün yerel işletmelere müşteri getiren botu test ettim.", "modern office team"),
            ("tension", "CEVAPSIZ MÜŞTERİLER", "İnsanlar bir işletmeyi ararken ilk olarak Google yorumlarına ve mesajlara ne kadar hızlı döndüğüne bakıyor.", "typing laptop office"),
            ("solution", "7/24 AKILLI DESTEK", "Yıldız Digital Studio sistemi her soruyu saniyeler içinde yanıtlıyor ve memnun müşteriyi yoruma yönlendiriyor.", "futuristic technology data"),
            ("cta", "YORUMA OTOMASYON YAZ", "İşletmende bu sistemi kurup ilk haftadan fark görmek için yoruma OTOMASYON yaz, DM'den paylaşayım.", "modern office building"),
        ],
    },
]

SEMANTIC_RULES: list[tuple[tuple[str, ...], list[str]]] = [
    (("whatsapp", "dm", "mesaj", "smartphone", "randevu"), ["smartphone business", "typing phone office", "business communication"]),
    (("excel", "fatura", "pdf", "tablo", "belge", "spreadsheet"), ["spreadsheet computer", "business documents", "typing laptop"]),
    (("video", "içerik", "sosyal", "editing", "medya"), ["video editing laptop", "creative studio desk", "working computer"]),
    (("teklif", "satış", "para", "gelir", "calculator", "finance"), ["finance calculator", "business meeting", "financial chart"]),
    (("yapay zeka", "ai", "otomasyon", "coding", "sistem", "data"), ["coding software", "data analytics", "artificial intelligence"]),
    (("gece", "stres", "kayıp", "stressed", "late"), ["working late night", "stressed office", "busy office"]),
    (("demo", "handshake", "executive", "building", "ileteyim"), ["business handshake", "confident executive", "modern office building"]),
]

BANNED_TAGS = ("piggy", "cartoon", "animation", "3d", "illustration", "abstract", "dollar", "bitcoin", "crypto", "happy", "celebrat", "party", "dance", "funny", "meme", "neon", "fractal", "confetti", "emoji")


class StudioMemory:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict[str, Any] = {"day_counter": 1, "used_video_ids": [], "history": []}
        if path.exists():
            try:
                self.data.update(json.loads(path.read_text(encoding="utf-8")))
            except Exception:
                pass

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")


def build_next_episode(mem: StudioMemory) -> EpisodePack:
    day = int(mem.data.get("day_counter", 1))
    tpl = EPISODES[(day - 1) % len(EPISODES)]
    scenes = [
        Scene(index=i, mood=m, kpi_badge=b.format(day=day), voiceover=v.format(day=day), visual_hint=vh)
        for i, (m, b, v, vh) in enumerate(tpl["scenes"], start=1)
    ]
    slug = re.sub(r"[^a-z0-9]+", "_", tpl["title"].lower()).strip("_")[:36]
    return EpisodePack(
        day_num=day,
        slug=f"gun{day:02d}_{slug}",
        title=tpl["title"],
        hook=tpl["hook"].format(day=day),
        metric=tpl["metric"],
        roi=tpl["roi"],
        problem=tpl["problem"],
        solution=tpl["solution"],
        steps=list(tpl["steps"]),
        hashtags=list(tpl["hashtags"]),
        scenes=scenes,
    )


def _search_pixabay_film(query: str, used: set[str], api_key: str) -> tuple[str, str] | None:
    if not api_key:
        return None
    q_words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2}
    for page in (1, 2, 3):
        try:
            r = requests.get(
                "https://pixabay.com/api/videos/",
                params={"key": api_key, "q": query, "video_type": "film", "per_page": 20, "page": page, "safesearch": "true"},
                timeout=15,
            )
            if not r.ok:
                return None
            hits = r.json().get("hits") or []
            if not hits:
                break
            scored: list[tuple[int, str, str]] = []
            for hit in hits:
                vid = f"pb_{hit.get('id', '')}"
                if not vid or vid in used:
                    continue
                tags_l = str(hit.get("tags") or "").lower()
                if any(bad in tags_l for bad in BANNED_TAGS):
                    continue
                t_words = {w for w in re.findall(r"[a-z]+", tags_l) if len(w) > 2}
                rel = len(q_words & t_words)
                vids = hit.get("videos") or {}
                best = None
                for tier in ("large", "medium", "small"):
                    item = vids.get(tier) or {}
                    url = str(item.get("url") or "").strip()
                    w = int(item.get("width") or 0)
                    if url and w >= 1080:
                        best = (rel * 1000 + 2200 + min(w, 3840), vid, url)
                        break
                if best is None:
                    for tier in ("medium", "large", "small"):
                        item = vids.get(tier) or {}
                        url = str(item.get("url") or "").strip()
                        w = int(item.get("width") or 0)
                        if url and w >= 720:
                            best = (rel * 1000 + min(w, 1920), vid, url)
                            break
                if best is not None:
                    scored.append(best)
            if scored:
                scored.sort(key=lambda x: x[0], reverse=True)
                return scored[0][1], scored[0][2]
        except Exception:
            return None
    return None


def _fetch_scene_clip(sc: Scene, seconds: float, work_dir: Path, mem: StudioMemory, session_used: set[str]) -> tuple[Path, str]:
    api_key = _env("PIXABAY_API_KEY")
    used = {str(x) for x in mem.data.get("used_video_ids", [])} | session_used
    low = f"{sc.voiceover} {sc.visual_hint}".lower()
    queries: list[str] = [sc.visual_hint]
    for kws, mapped in SEMANTIC_RULES:
        if any(k in low for k in kws):
            for q in mapped:
                if q not in queries:
                    queries.append(q)
    for fallback_q in ("modern office laptop", "business team office", "data analytics screen"):
        if fallback_q not in queries:
            queries.append(fallback_q)

    raw_mp4 = work_dir / f"raw_{sc.index:02d}.mp4"
    out_mp4 = work_dir / f"bg_{sc.index:02d}.mp4"
    for q in queries[:6]:
        found = _search_pixabay_film(q, used, api_key)
        if not found:
            continue
        vid, url = found
        try:
            with requests.get(url, stream=True, timeout=45, headers={"User-Agent": "YildizStudio/1.0"}) as r:
                if not r.ok:
                    continue
                with open(raw_mp4, "wb") as f:
                    for chunk in r.iter_content(chunk_size=262144):
                        if chunk:
                            f.write(chunk)
            if not raw_mp4.exists() or raw_mp4.stat().st_size < 20_000:
                continue
            _run([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(raw_mp4),
                "-t", f"{seconds:.3f}",
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.08:brightness=-0.04:saturation=0.92,vignette=PI/5,format=yuv420p",
                "-r", "30", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-an",
                str(out_mp4),
            ])
            session_used.add(vid)
            arr = list(mem.data.get("used_video_ids", []))
            if vid not in arr:
                arr.append(vid)
            mem.data["used_video_ids"] = arr[-500:]
            with contextlib.suppress(Exception):
                raw_mp4.unlink()
            return out_mp4, vid
        except Exception:
            with contextlib.suppress(Exception):
                raw_mp4.unlink()
    raise RuntimeError(f"Kalite Kilidi: Sahne {sc.index} icin gercek Pixabay HD film klibi bulunamadi.")


def _write_wav(path: Path, samples: list[float], sr: int = 44100) -> Path:
    buf = bytearray()
    for s in samples:
        buf.extend(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767.0)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(buf))
    return path


def _gen_music_bed(duration: float, out_wav: Path, sr: int = 44100) -> Path:
    total = max(sr, int(duration * sr))
    beat_sec = 60.0 / 104.0
    chords = [(110.0, 164.81, 220.0, 261.63), (87.31, 130.81, 174.61, 220.0), (130.81, 164.81, 196.0, 261.63), (98.0, 146.83, 196.0, 246.94)]
    samples = [0.0] * total
    fi, fo = int(0.7 * sr), int(1.2 * sr)
    for i in range(total):
        t = i / sr
        bp = t / beat_sec
        root, fifth, octv, top = chords[int(bp // 4) % 4]
        in_b = bp - math.floor(bp)
        pulse = 0.65 + 0.35 * (math.sin(2.0 * math.pi * (t / (beat_sec * 2.0))) ** 2)
        pad = (0.22 * math.sin(2 * math.pi * root * t) + 0.14 * math.sin(2 * math.pi * fifth * t) + 0.10 * math.sin(2 * math.pi * octv * t) + 0.06 * math.sin(2 * math.pi * top * t)) * pulse
        kick = 0.0
        if (int(bp) % 4) in (0, 2) and in_b < 0.22:
            kt = in_b * beat_sec
            kick = 0.32 * math.sin(2 * math.pi * (92.0 * math.exp(-kt * 16.0) + 42.0) * kt) * math.exp(-kt * 14.0)
        arp_f = (root * 2, fifth * 2, octv * 2, top * 2)[int(bp * 2) % 4]
        arp = 0.045 * math.sin(2 * math.pi * arp_f * t) * math.exp(-((bp * 2 - math.floor(bp * 2)) * 5.5))
        env = (i / max(1, fi)) if i < fi else (max(0.0, (total - i) / max(1, fo)) if i > total - fo else 1.0)
        samples[i] = (pad + kick + arp) * env * 0.72
    return _write_wav(out_wav, samples, sr)


def _gen_sfx(kind: str, out_wav: Path, sr: int = 44100) -> Path:
    dur = 0.50 if kind == "boom" else 0.34
    samples = []
    for i in range(int(dur * sr)):
        t = i / sr
        p = t / dur
        if kind == "boom":
            s = math.sin(2 * math.pi * (105.0 * math.exp(-p * 2.5) + 38.0) * t) * ((1.0 - p) ** 1.8) * 0.85
        elif kind == "ping":
            s = (math.sin(2 * math.pi * 880.0 * t) * 0.5 + math.sin(2 * math.pi * 1318.5 * t) * 0.35) * ((1.0 - p) ** 2.6)
        else:
            s = math.sin(2 * math.pi * (220.0 + 1800.0 * p) * t) * math.sin(math.pi * p) * 0.38
        samples.append(s)
    return _write_wav(out_wav, samples, sr)


def _tts_phonetic(text: str) -> str:
    for src, dst in [
        ("Yıldız Digital Studio", "Yıldız Dijital Stüdyo"),
        ("WhatsApp", "Vatsap"),
        ("CRM", "Si Ar Em"),
        ("PDF", "Pe De Fe"),
        ("ROI", "Ar O Ay"),
        ("DM", "Di Em"),
        ("AI", "Ey Ay"),
        ("7/24", "yedi yirmi dört"),
    ]:
        text = text.replace(src, dst)
    return text


async def _synth_tts(text: str, out_mp3: Path) -> None:
    import edge_tts
    await edge_tts.Communicate(text=text, voice="tr-TR-AhmetNeural", rate="+5%", pitch="-2Hz").save(str(out_mp3))


def _fmt_ass(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def _produce_audio(scenes: list[Scene], tmp: Path) -> tuple[Path, Path, list[float]]:
    whoosh, boom, ping = _gen_sfx("whoosh", tmp / "sfx_w.wav"), _gen_sfx("boom", tmp / "sfx_b.wav"), _gen_sfx("ping", tmp / "sfx_p.wav")
    wavs, durs, sfx_events = [], [], []
    ass_lines = ["""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Yildiz,Noto Sans,60,&H00FFFFFF,&H00EED322,&H00000000,&H99050816,1,0,0,0,100,100,0,0,1,5,3,2,72,148,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]

    cursor = 0.0
    for sc in scenes:
        raw_mp3 = tmp / f"vo_raw_{sc.index:02d}.mp3"
        clean_wav = tmp / f"vo_{sc.index:02d}.wav"
        asyncio.run(_synth_tts(_tts_phonetic(sc.voiceover), raw_mp3))
        pad = 0.14 + (0.45 if sc.index == len(scenes) else 0.0)
        _run([
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-af", f"silenceremove=start_periods=1:start_duration=0.03:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.03:start_threshold=-46dB,areverse,apad=pad_dur={pad:.2f},aresample=48000,aformat=channel_layouts=stereo",
            str(clean_wav),
        ])
        dur = max(1.8, _ffprobe_dur(clean_wav))
        wavs.append(clean_wav)
        durs.append(dur)

        tokens = [w for w in sc.voiceover.split() if w.strip()]
        step = max(0.8, dur - pad) / max(1, len(tokens))
        for i in range(0, len(tokens), 3):
            grp = tokens[i : i + 3]
            for ai in range(len(grp)):
                st, en = cursor + (i + ai) * step, cursor + (i + ai + 1) * step
                parts = [f"{{\\c&H00EED322&}}{w}{{\\c&H00FFFFFF&}}" if j == ai else w for j, w in enumerate(grp)]
                ass_lines.append(f"Dialogue: 0,{_fmt_ass(st)},{_fmt_ass(en)},Yildiz,,0,0,0,,{' '.join(parts)}")

        sfx_events.append((0.02 if sc.index == 1 else max(0.0, cursor - 0.04), boom if sc.index == 1 else (ping if sc.mood in ("solution", "cta") else whoosh)))
        cursor += dur

    (tmp / "vo_list.txt").write_text("\n".join(f"file '{w.name}'" for w in wavs), encoding="utf-8")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "vo_list.txt", "-c", "copy", "vo_all.wav"], cwd=tmp)
    bed = _gen_music_bed(cursor + 0.5, tmp / "bed.wav")

    inputs = ["-i", "vo_all.wav", "-i", bed.name]
    fparts = ["[0:a]volume=1.08[vo]", "[1:a]volume=0.22[bed]"]
    tags = ["[vo]", "[bed]"]
    for idx, (at_s, sp) in enumerate(sfx_events, start=2):
        inputs.extend(["-i", sp.name])
        ms = int(round(at_s * 1000))
        fparts.append(f"[{idx}:a]adelay={ms}|{ms},volume=0.38[s{idx}]")
        tags.append(f"[s{idx}]")
    fparts.append(f"{''.join(tags)}amix=inputs={len(tags)}:duration=first:normalize=0[m];[m]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[out]")

    master = tmp / "master.m4a"
    _run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fparts), "-map", "[out]", "-c:a", "aac", "-b:a", "192k", master.name], cwd=tmp)
    ass_path = tmp / "subs.ass"
    ass_path.write_text("\n".join(ass_lines), encoding="utf-8")
    return master, ass_path, durs


def _render_hud(sc: Scene, total: int, out_png: Path) -> Path:
    w, h = 1080, 1920
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(0, 340, 6):
        d.rectangle((0, y, w, y + 6), fill=(5, 8, 22, int(170 * (1.0 - y / 340.0))))
    for y in range(1260, h, 6):
        d.rectangle((0, y, w, y + 6), fill=(5, 8, 22, int(200 * ((y - 1260) / (h - 1260)))))
    left, right = 72, w - 148
    accent = {"crisis": "#F43F5E", "solution": "#22D3EE", "cta": "#8B5CF6"}.get(sc.mood, "#22D3EE")
    d.rounded_rectangle((left, 206, right, 211), radius=3, fill=(255, 255, 255, 45))
    d.rounded_rectangle((left, 206, left + max(24, int((right - left) * (sc.index / max(1, total)))), 211), radius=3, fill=_rgba(accent, 240))
    d.text((left, 226), "YILDIZ DIGITAL STUDIO", font=_load_font(22, bold=True), fill=(248, 250, 252, 245))
    kf = _load_font(27, bold=True)
    kw, kh = _measure(d, sc.kpi_badge, kf, 0)
    kbox = (left, 276, min(right, left + kw + 44), 276 + kh + 22)
    d.rounded_rectangle(kbox, radius=14, fill=(8, 13, 28, 218), outline=_rgba(accent, 220), width=2)
    d.text((kbox[0] + 22, kbox[1] + 9), sc.kpi_badge, font=kf, fill=_rgba(accent, 255))
    img.save(out_png, format="PNG")
    return out_png


def _bg_canvas(size: tuple[int, int], photo: Path | None, s: int) -> Image.Image:
    w, h = size
    base = Image.new("RGBA", size, _rgba("#050816"))
    if photo and photo.exists():
        with Image.open(photo) as im:
            fit = ImageOps.fit(im.convert("RGB"), size, method=_resample()).convert("RGBA")
        base = Image.alpha_composite(fit, Image.new("RGBA", size, (5, 8, 22, 188)))
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((int(w * 0.55), -int(h * 0.10), int(w * 1.15), int(h * 0.36)), fill=_rgba("#8B5CF6", 75))
    gd.ellipse((-int(w * 0.15), int(h * 0.65), int(w * 0.45), int(h * 1.10)), fill=_rgba("#22D3EE", 45))
    return Image.alpha_composite(base, glow.filter(ImageFilter.GaussianBlur(105 * s)))


def render_post(ep: EpisodePack, hero: Path | None, out_path: Path) -> Path:
    s = 2
    w, h = 1080 * s, 1350 * s
    img = _bg_canvas((w, h), hero, s)
    d = ImageDraw.Draw(img)
    m = 72 * s
    d.text((m, 68 * s), "YILDIZ DIGITAL STUDIO", font=_load_font(26 * s, bold=True), fill=_rgba("#F8FAFC"))
    pill = f"GÜN {ep.day_num} • BUILD IN PUBLIC"
    pf = _load_font(19 * s, bold=True)
    pw, ph = _measure(d, pill, pf, 0)
    pbox = (w - m - pw - 32 * s, 64 * s, w - m, 64 * s + ph + 18 * s)
    d.rounded_rectangle(pbox, radius=999, fill=(15, 23, 42, 215), outline=_rgba("#22D3EE", 155), width=2)
    d.text((pbox[0] + 16 * s, pbox[1] + 8 * s), pill, font=pf, fill=_rgba("#22D3EE"))
    d.line((m, 128 * s, w - m, 128 * s), fill=(255, 255, 255, 36), width=2)

    tf, tw = _fit_text(d, ep.hook, w - 2 * m, 230 * s, 62 * s, 36 * s, bold=True, spacing=10 * s)
    d.multiline_text((m, 162 * s), tw, font=tf, fill=_rgba("#F8FAFC"), spacing=10 * s)

    tmpl = ep.day_num % 3
    if tmpl == 1:
        # Sablon A: Bar Chart Karsilastirma
        c1 = (m, 430 * s, w - m, 735 * s)
        d.rounded_rectangle(c1, radius=24 * s, fill=(9, 14, 28, 232), outline=(255, 255, 255, 42), width=3)
        mf, mw = _fit_text(d, ep.metric, c1[2] - c1[0] - 60 * s, 86 * s, 64 * s, 34 * s, bold=True)
        d.multiline_text((c1[0] + 30 * s, c1[1] + 28 * s), mw, font=mf, fill=_rgba("#22D3EE"))
        d.text((c1[0] + 30 * s, c1[1] + 116 * s), ep.roi[:64], font=_load_font(24 * s), fill=_rgba("#CBD5E1"))
        bx1, bx2 = c1[0] + 30 * s, c1[2] - 30 * s
        bw = bx2 - bx1
        d.text((bx1, c1[1] + 168 * s), "MANUEL SÜREÇ (SAATLER / MÜŞTERİ KAYBI)", font=_load_font(18 * s, bold=True), fill=_rgba("#F43F5E"))
        d.rounded_rectangle((bx1, c1[1] + 196 * s, bx2, c1[1] + 214 * s), radius=9 * s, fill=(30, 41, 59, 220))
        d.rounded_rectangle((bx1, c1[1] + 196 * s, bx1 + int(bw * 0.90), c1[1] + 214 * s), radius=9 * s, fill=_rgba("#F43F5E", 230))
        d.text((bx1, c1[1] + 230 * s), "YILDIZ DIGITAL AI OTOMASYONU (SANİYELER / 7/24)", font=_load_font(18 * s, bold=True), fill=_rgba("#22D3EE"))
        d.rounded_rectangle((bx1, c1[1] + 258 * s, bx2, c1[1] + 276 * s), radius=9 * s, fill=(30, 41, 59, 220))
        d.rounded_rectangle((bx1, c1[1] + 258 * s, bx1 + int(bw * 0.14), c1[1] + 276 * s), radius=9 * s, fill=_rgba("#22D3EE", 255))
    elif tmpl == 2:
        # Sablon B: 3 Adimda Otomasyon Mimarisi
        y0 = 430 * s
        for idx, st in enumerate(ep.steps[:3], start=1):
            box = (m, y0 + (idx - 1) * 102 * s, w - m, y0 + (idx - 1) * 102 * s + 86 * s)
            d.rounded_rectangle(box, radius=18 * s, fill=(10, 15, 30, 232), outline=_rgba("#22D3EE", 130), width=2)
            d.text((box[0] + 24 * s, box[1] + 24 * s), f"0{idx}", font=_load_font(28 * s, bold=True), fill=_rgba("#22D3EE"))
            d.text((box[0] + 92 * s, box[1] + 26 * s), st[:52], font=_load_font(25 * s, bold=True), fill=_rgba("#F8FAFC"))
    else:
        # Sablon C: Build in Public Gunluk Raporu
        c1 = (m, 430 * s, w - m, 735 * s)
        d.rounded_rectangle(c1, radius=24 * s, fill=(9, 14, 28, 232), outline=_rgba("#8B5CF6", 170), width=3)
        d.text((c1[0] + 30 * s, c1[1] + 28 * s), f"KURULAN SİSTEM: {ep.title.upper()}", font=_load_font(20 * s, bold=True), fill=_rgba("#8B5CF6"))
        mf, mw = _fit_text(d, ep.metric, c1[2] - c1[0] - 60 * s, 90 * s, 66 * s, 36 * s, bold=True)
        d.multiline_text((c1[0] + 30 * s, c1[1] + 74 * s), mw, font=mf, fill=_rgba("#22D3EE"))
        rf, rw = _fit_text(d, ep.roi, c1[2] - c1[0] - 60 * s, 100 * s, 28 * s, 20 * s)
        d.multiline_text((c1[0] + 30 * s, c1[1] + 185 * s), rw, font=rf, fill=_rgba("#E2E8F0"))

    gap = 22 * s
    cw = (w - 2 * m - gap) // 2
    for box, lbl, txt, col in [
        ((m, 765 * s, m + cw, 1020 * s), "MEVCUT SORUN", ep.problem, "#F43F5E"),
        ((m + cw + gap, 765 * s, w - m, 1020 * s), "OTONOM ÇÖZÜM", ep.solution, "#22D3EE"),
    ]:
        d.rounded_rectangle(box, radius=20 * s, fill=(10, 15, 30, 228), outline=(255, 255, 255, 34), width=2)
        d.text((box[0] + 24 * s, box[1] + 22 * s), lbl, font=_load_font(20 * s, bold=True), fill=_rgba(col))
        bf, bw_t = _fit_text(d, txt, box[2] - box[0] - 48 * s, 175 * s, 26 * s, 18 * s, spacing=7 * s)
        d.multiline_text((box[0] + 24 * s, box[1] + 62 * s), bw_t, font=bf, fill=_rgba("#F1F5F9"), spacing=7 * s)

    cbox = (m, 1050 * s, w - m, 1185 * s)
    d.rounded_rectangle(cbox, radius=20 * s, fill=(18, 26, 52, 240), outline=_rgba("#8B5CF6", 200), width=3)
    d.text((cbox[0] + 28 * s, cbox[1] + 28 * s), "Yoruma OTOMASYON Yaz • Canlı Demo DM'de", font=_load_font(31 * s, bold=True), fill=_rgba("#FFFFFF"))
    d.text((cbox[0] + 28 * s, cbox[1] + 84 * s), "Kendi işletmen için 48 saatte kurulum ve risksiz test.", font=_load_font(22 * s), fill=_rgba("#94A3B8"))
    d.text((m, 1236 * s), "Yıldız Digital Studio   •   AI Otomasyon & Büyüme Sistemleri", font=_load_font(22 * s, bold=True), fill=_rgba("#94A3B8"))
    img.convert("RGB").resize((1080, 1350), resample=_resample()).save(out_path, format="PNG", optimize=True)
    return out_path


def render_story(ep: EpisodePack, hero: Path | None, out_path: Path) -> Path:
    s = 2
    w, h = 1080 * s, 1920 * s
    img = _bg_canvas((w, h), hero, s)
    d = ImageDraw.Draw(img)
    m = 78 * s
    d.text((m, 270 * s), f"YILDIZ DIGITAL STUDIO • GÜN {ep.day_num}", font=_load_font(24 * s, bold=True), fill=_rgba("#22D3EE"))
    hf, hw = _fit_text(d, ep.hook, w - 2 * m, 310 * s, 64 * s, 36 * s, bold=True, spacing=12 * s)
    d.multiline_text((m, 355 * s), hw, font=hf, fill=_rgba("#F8FAFC"), spacing=12 * s)

    sbox = (m, 710 * s, w - m, 1010 * s)
    d.rounded_rectangle(sbox, radius=24 * s, fill=(10, 15, 30, 232), outline=_rgba("#22D3EE", 165), width=3)
    mf, mw = _fit_text(d, ep.metric, sbox[2] - sbox[0] - 56 * s, 96 * s, 60 * s, 34 * s, bold=True)
    d.multiline_text((sbox[0] + 28 * s, sbox[1] + 32 * s), mw, font=mf, fill=_rgba("#22D3EE"))
    rf, rw = _fit_text(d, f"{ep.roi} — {ep.solution}", sbox[2] - sbox[0] - 56 * s, 130 * s, 28 * s, 20 * s, spacing=8 * s)
    d.multiline_text((sbox[0] + 28 * s, sbox[1] + 138 * s), rw, font=rf, fill=_rgba("#E2E8F0"), spacing=8 * s)

    qbox = (m, 1060 * s, w - m, 1440 * s)
    d.rounded_rectangle(qbox, radius=24 * s, fill=(18, 26, 52, 238), outline=_rgba("#8B5CF6", 195), width=3)
    d.text((qbox[0] + 28 * s, qbox[1] + 28 * s), "CANLI DEMO İSTEYENLER", font=_load_font(22 * s, bold=True), fill=_rgba("#22D3EE"))
    qf, qw = _fit_text(d, "İşletmende otomasyona bağlamak istediğin ilk süreç hangisi?", qbox[2] - qbox[0] - 56 * s, 145 * s, 38 * s, 24 * s, bold=True, spacing=8 * s)
    d.multiline_text((qbox[0] + 28 * s, qbox[1] + 76 * s), qw, font=qf, fill=_rgba("#FFFFFF"), spacing=8 * s)
    d.text((qbox[0] + 28 * s, qbox[1] + 285 * s), "DM'den OTOMASYON yaz, sistemi göstereyim.", font=_load_font(27 * s, bold=True), fill=_rgba("#22D3EE"))
    img.convert("RGB").resize((1080, 1920), resample=_resample()).save(out_path, format="PNG", optimize=True)
    return out_path


def produce_package(out_root: Path, mem: StudioMemory) -> dict[str, Any]:
    ep = build_next_episode(mem)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    pkg_dir = out_root / f"{ts}_{ep.slug}"
    tmp = pkg_dir / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    master_audio, ass_path, durs = _produce_audio(ep.scenes, tmp)
    session_used: set[str] = set()
    scene_clips: list[Path] = []
    hero_frame: Path | None = None

    for sc, dur in zip(ep.scenes, durs):
        bg_mp4, _ = _fetch_scene_clip(sc, dur, tmp, mem, session_used)
        if hero_frame is None:
            hf = tmp / "hero.png"
            _run(["ffmpeg", "-y", "-ss", "0.4", "-i", bg_mp4.name, "-vframes", "1", hf.name], cwd=tmp)
            if hf.exists():
                hero_frame = hf
        hud = _render_hud(sc, len(ep.scenes), tmp / f"hud_{sc.index:02d}.png")
        comp = tmp / f"comp_{sc.index:02d}.mp4"
        _run([
            "ffmpeg", "-y", "-i", bg_mp4.name, "-i", hud.name,
            "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p[v]",
            "-map", "[v]", "-t", f"{dur:.3f}", "-r", "30",
            "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", comp.name,
        ], cwd=tmp)
        scene_clips.append(comp)

    (tmp / "concat.txt").write_text("\n".join(f"file '{c.name}'" for c in scene_clips), encoding="utf-8")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "joined.mp4"], cwd=tmp)

    reel_path = pkg_dir / f"REEL_{ep.slug}.mp4"
    _run([
        "ffmpeg", "-y", "-i", "joined.mp4", "-i", master_audio.name,
        "-vf", f"ass={ass_path.name},format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1", "-pix_fmt", "yuv420p",
        "-crf", "17", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest", str(reel_path),
    ], cwd=tmp)

    post_path = render_post(ep, hero_frame, pkg_dir / f"POST_{ep.slug}.png")
    story_path = render_story(ep, hero_frame, pkg_dir / f"STORY_{ep.slug}.png")
    shutil.rmtree(tmp, ignore_errors=True)

    caption = (
        f"{ep.hook}\n\n"
        f"• Sorun: {ep.problem}\n"
        f"• Çözüm: {ep.solution}\n"
        f"• Etki: {ep.metric} — {ep.roi}\n\n"
        f"Kendi işletmen için canlı demo görmek istiyorsan yoruma OTOMASYON yaz, DM'den ileteyim.\n\n"
        f"{' '.join(ep.hashtags)}"
    )
    if not reel_path.exists() or reel_path.stat().st_size < 1_000_000:
        raise RuntimeError("QA Hatasi: Reel dosyasi eksik veya dusuk boyutlu.")
    if not post_path.exists() or post_path.stat().st_size < 100_000:
        raise RuntimeError("QA Hatasi: Post gorseli eksik veya bozuk.")
    dur_total = round(_ffprobe_dur(reel_path), 2)
    if dur_total < 12.0 or dur_total > 45.0:
        raise RuntimeError(f"QA Hatasi: Video suresi uygun degil ({dur_total} sn)")

    return {
        "episode": ep,
        "dir": pkg_dir,
        "video": reel_path,
        "post": post_path,
        "story": story_path,
        "caption": caption,
        "duration": dur_total,
    }