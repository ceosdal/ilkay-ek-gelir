from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import textwrap
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from runtime import ensure_dir, normalize_whitespace, slugify, write_json, write_text


REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "output"
VIDEO_DIR = OUTPUT_DIR / "video_assets"
READY_DIR = OUTPUT_DIR / "ready_to_publish"


class SubtitleCue(BaseModel):
    index: int
    start_ms: int
    end_ms: int
    text: str


class VideoRenderResult(BaseModel):
    slug: str
    title: str
    language: str = "tr"
    video_path: str = ""
    audio_path: str = ""
    subtitle_srt: str = ""
    subtitle_ass: str = ""
    status: str = "pending"
    render_engine: str = "none"
    notes: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(slots=True)
class VideoAssets:
    slug: str
    title: str
    script: str
    language: str
    audio_path: Path
    srt_path: Path
    ass_path: Path
    mp4_path: Path
    status: str
    render_engine: str
    notes: list[str]


DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
DEFAULT_FPS = 30



def _now_slug(title: str) -> str:
    return slugify(normalize_whitespace(title)) or hashlib.sha1(title.encode("utf-8")).hexdigest()[:10]



def _split_script(script: str, max_words: int = 7) -> list[str]:
    words = [word for word in normalize_whitespace(script).split(" ") if word]
    if not words:
        return []
    chunks: list[str] = []
    for idx in range(0, len(words), max_words):
        chunks.append(" ".join(words[idx : idx + max_words]))
    return chunks



def _word_duration_ms(text: str, language: str) -> int:
    base = 320 if language.startswith("tr") else 280
    factor = max(1, len([w for w in text.split() if w]))
    return max(700, base * factor)



def build_subtitles(script: str, language: str = "tr") -> list[SubtitleCue]:
    chunks = _split_script(script, max_words=6 if language.startswith("tr") else 7)
    cues: list[SubtitleCue] = []
    current = 0
    for index, chunk in enumerate(chunks, start=1):
        duration = _word_duration_ms(chunk, language)
        cues.append(SubtitleCue(index=index, start_ms=current, end_ms=current + duration, text=chunk))
        current += duration
    if not cues and script.strip():
        duration = _word_duration_ms(script, language)
        cues.append(SubtitleCue(index=1, start_ms=0, end_ms=duration, text=normalize_whitespace(script)))
    return cues



def _format_timestamp(ms: int) -> str:
    hours, remainder = divmod(max(0, ms), 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"



def subtitles_to_srt(cues: list[SubtitleCue]) -> str:
    blocks = []
    for cue in cues:
        blocks.append(f"{cue.index}\n{_format_timestamp(cue.start_ms)} --> {_format_timestamp(cue.end_ms)}\n{cue.text}\n")
    return "\n".join(blocks).strip() + ("\n" if blocks else "")



def subtitles_to_ass(cues: list[SubtitleCue], title: str) -> str:
    header = f"""[Script Info]\nTitle: {title}\nScriptType: v4.00+\nPlayResX: {DEFAULT_WIDTH}\nPlayResY: {DEFAULT_HEIGHT}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,Arial,54,&H00FFFFFF,&H000000FF,&H00111111,&HAA000000,-1,0,0,0,100,100,0,0,1,3,1,2,60,60,72,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"""
    lines = []
    for cue in cues:
        start = _format_timestamp(cue.start_ms).replace(",", ".")
        end = _format_timestamp(cue.end_ms).replace(",", ".")
        text = cue.text.replace("\n", " ")
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")
    return header + "\n".join(lines) + ("\n" if lines else "")



def _tts_available() -> bool:
    try:
        import edge_tts  # noqa: F401

        return True
    except Exception:
        return False



def _synth_fallback_wave(text: str, out_path: Path, language: str = "tr") -> Path:
    sample_rate = 22050
    words = max(1, len([w for w in text.split() if w]))
    duration_seconds = max(4.0, min(24.0, words * (0.45 if language.startswith("tr") else 0.38)))
    total_frames = int(sample_rate * duration_seconds)
    amplitude = 0.16
    frequency = 180 if language.startswith("tr") else 220
    with wave.open(str(out_path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        for frame in range(total_frames):
            value = int(32767 * amplitude * math.sin(2 * math.pi * frequency * (frame / sample_rate)))
            wav_file.writeframesraw(value.to_bytes(2, byteorder="little", signed=True))
    return out_path



def synthesize_audio(script: str, out_dir: Path, language: str = "tr", voice: str | None = None) -> tuple[Path, bool, str]:
    out_dir = ensure_dir(out_dir)
    slug = _now_slug(script[:60] or "video")
    mp3_path = out_dir / f"{slug}.mp3"
    if _tts_available():
        try:
            import edge_tts

            speaker = voice or ("tr-TR-EmelNeural" if language.startswith("tr") else "en-US-JennyNeural")
            communicate = edge_tts.Communicate(script, speaker)
            import asyncio

            async def _run() -> None:
                await communicate.save(str(mp3_path))

            asyncio.run(_run())
            return mp3_path, True, speaker
        except Exception as exc:
            notes = f"edge-tts failed: {exc}"
        else:
            notes = "edge-tts ok"
    else:
        notes = "edge-tts unavailable"

    wav_path = out_dir / f"{slug}_fallback.wav"
    _synth_fallback_wave(script, wav_path, language=language)
    try:
        subprocess.run(["ffmpeg", "-y", "-i", str(wav_path), str(mp3_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wav_path.unlink(missing_ok=True)
        return mp3_path, False, notes
    except Exception:
        return wav_path, False, notes



def _ffmpeg_exists() -> bool:
    return shutil.which("ffmpeg") is not None



def _build_gradient_video(background_path: Path, duration_s: float = 10.0, width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT) -> Path:
    try:
        from PIL import Image, ImageDraw
    except Exception as exc:
        raise RuntimeError(f"Pillow unavailable: {exc}") from exc

    background_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), "#0f172a")
    draw = ImageDraw.Draw(img)
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(15 + 18 * ratio)
        g = int(23 + 40 * ratio)
        b = int(42 + 70 * ratio)
        draw.line((0, y, width, y), fill=(r, g, b))
    draw.ellipse((int(width * 0.05), int(height * 0.08), int(width * 0.55), int(height * 0.42)), fill=(56, 189, 248))
    draw.ellipse((int(width * 0.50), int(height * 0.60), int(width * 0.98), int(height * 0.98)), fill=(167, 139, 250))
    img.save(background_path)
    return background_path



def _render_with_ffmpeg(background: Path, audio: Path, srt_path: Path, mp4_path: Path, ass_path: Path, duration_s: float) -> tuple[bool, str]:
    if not _ffmpeg_exists():
        return False, "ffmpeg missing"

    font_escape = str(ass_path).replace("\\", "/")
    filter_complex = (
        f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},format=yuv420p,"
        f"subtitles='{font_escape}':force_style='Alignment=2,Fontsize=34,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00111111&,BorderStyle=3,Outline=2,Shadow=1'"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(background),
        "-i",
        str(audio),
        "-t",
        f"{duration_s:.2f}",
        "-vf",
        filter_complex,
        "-r",
        str(DEFAULT_FPS),
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        "-shortest",
        str(mp4_path),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, "ffmpeg render ok"
    except Exception as exc:
        return False, str(exc)



def render_vertical_video(
    script: str,
    title: str,
    out_dir: Path | None = None,
    language: str = "tr",
    voice: str | None = None,
    source_id: str | None = None,
) -> VideoRenderResult:
    out_dir = ensure_dir(out_dir or (VIDEO_DIR / datetime.now(timezone.utc).date().isoformat()))
    slug = _now_slug(title or script or source_id or "video")
    video_dir = ensure_dir(out_dir / slug)
    cues = build_subtitles(script, language=language)
    srt_path = video_dir / f"{slug}.srt"
    ass_path = video_dir / f"{slug}.ass"
    srt_path.write_text(subtitles_to_srt(cues), encoding="utf-8")
    ass_path.write_text(subtitles_to_ass(cues, title or slug), encoding="utf-8")

    audio_path, used_tts, speaker = synthesize_audio(script, video_dir, language=language, voice=voice)
    background = _build_gradient_video(video_dir / f"{slug}_background.png")
    mp4_path = video_dir / f"{slug}.mp4"
    duration_s = max(8.0, min(35.0, (cues[-1].end_ms / 1000.0) if cues else 12.0))

    status = "rendered"
    render_engine = "ffmpeg"
    notes = [f"voice={speaker}", f"tts={'edge-tts' if used_tts else 'fallback'}"]
    ok = False
    if _ffmpeg_exists():
        ok, reason = _render_with_ffmpeg(background, audio_path, srt_path, mp4_path, ass_path, duration_s)
        notes.append(reason)
    else:
        reason = "ffmpeg unavailable"
        notes.append(reason)

    if not ok:
        status = "skipped" if not _ffmpeg_exists() else "fallback"
        render_engine = "fallback"
        mp4_path = video_dir / f"{slug}.render.json"
        write_json(
            mp4_path,
            {
                "title": title,
                "script": script,
                "language": language,
                "source_id": source_id,
                "reason": reason,
                "notes": notes,
                "audio_path": str(audio_path),
                "subtitle_srt": str(srt_path),
                "subtitle_ass": str(ass_path),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
    return VideoRenderResult(
        slug=slug,
        title=title,
        language=language,
        video_path=str(mp4_path),
        audio_path=str(audio_path),
        subtitle_srt=str(srt_path),
        subtitle_ass=str(ass_path),
        status=status,
        render_engine=render_engine,
        notes=notes,
    )



def build_video_bundle(candidate: dict[str, Any], voice_pack: dict[str, Any] | None, out_dir: Path | None = None) -> VideoRenderResult:
    title = str(candidate.get("title") or candidate.get("topic") or "Video")
    script = normalize_whitespace(str(candidate.get("script") or candidate.get("caption") or candidate.get("content") or title))
    language = str(candidate.get("language") or candidate.get("metadata", {}).get("language", "tr"))
    voice = None
    if isinstance(voice_pack, dict):
        voice = str(voice_pack.get("voice", {}).get("tts_voice", "") or "") or None
    result = render_vertical_video(script, title, out_dir=out_dir, language=language, voice=voice, source_id=str(candidate.get("id", "")))
    manifest_path = Path(result.video_path).with_suffix(".manifest.json")
    write_json(manifest_path, result.model_dump())
    return result
