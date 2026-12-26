from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

import requests

from .schemas import CriticReport, PublishCandidate


TR_STOPWORDS = {
    "ve",
    "bir",
    "bu",
    "şu",
    "için",
    "ama",
    "ile",
    "çok",
    "daha",
    "gibi",
    "olan",
    "olarak",
    "ya",
    "da",
    "de",
    "mi",
    "mu",
    "mü",
    "niye",
    "neden",
    "nasıl",
    "bugün",
    "yarın",
    "hemen",
    "şimdi",
    "güven",
    "net",
    "kısa",
    "fayda",
    "satış",
}

SPAM_PATTERNS = [
    r"\bkesin\b",
    r"\bgaranti\b",
    r"\bhızlı para\b",
    r"\bkolay para\b",
    r"\bşimdi satın al\b",
    r"\bsınırli süre\b",
    r"\bsadece bugün\b",
    r"\bmilyon\b",
    r"\b%100\b",
]

HALLUCINATION_PATTERNS = [
    r"\bistatistiklere göre\b",
    r"\barastirmalara gore\b",
    r"\buzmanlar söylüyor\b",
    r"\bdünyanın en iyisi\b",
    r"\ben iyi\b",
    r"\btek çözüm\b",
]


@dataclass(slots=True)
class ScoringParts:
    brand_voice: int
    language: int
    spam: int
    hallucination: int
    link_health: int


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _word_tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü0-9#/@.-]+", text.lower())


def _score_brand_voice(candidate: PublishCandidate, voice_pack: dict[str, Any] | None) -> tuple[int, list[str]]:
    text = _normalize(" ".join([candidate.title, candidate.content, candidate.caption, candidate.cta, " ".join(candidate.hooks)]))
    issues: list[str] = []
    score = 100

    if voice_pack:
        avoid = voice_pack.get("voice", {}).get("avoid", []) if isinstance(voice_pack, dict) else []
        cta_rules = voice_pack.get("voice", {}).get("cta_rules", []) if isinstance(voice_pack, dict) else []
        hooks = voice_pack.get("voice", {}).get("hooks", []) if isinstance(voice_pack, dict) else []

        for item in avoid if isinstance(avoid, list) else []:
            if item and item.lower() in text:
                score -= 20
                issues.append(f"Avoid eşleşmesi: {item}")

        for rule in cta_rules if isinstance(cta_rules, list) else []:
            if rule and rule.lower() not in text:
                score -= 5
                issues.append(f"CTA kuralı eksik: {rule}")

        if hooks and not any(_normalize(hook) in text for hook in hooks if hook):
            score -= 10
            issues.append("Marka hook izi zayıf")

    if not candidate.title:
        score -= 15
        issues.append("Başlık boş")
    if len(candidate.content) < 80:
        score -= 20
        issues.append("İçerik kısa")

    return max(0, min(100, score)), issues


def _score_language(text: str) -> tuple[int, list[str]]:
    tokens = _word_tokens(text)
    issues: list[str] = []
    if not tokens:
        return 0, ["Metin boş"]

    tr_hits = sum(1 for token in tokens if token in TR_STOPWORDS)
    englishish = sum(1 for token in tokens if re.fullmatch(r"[a-z]+", token) and token not in TR_STOPWORDS)
    uppercase_ratio = 0
    letters = [c for c in text if c.isalpha()]
    if letters:
        uppercase_ratio = sum(1 for c in letters if c.isupper()) / max(1, len(letters))

    score = 100
    if tr_hits < 3:
        score -= 20
        issues.append("Türkçe akış zayıf")
    if englishish > len(tokens) * 0.45:
        score -= 15
        issues.append("İngilizce karışımı fazla")
    if text.count("!!!") > 0 or text.count("??") > 0:
        score -= 10
        issues.append("Aşırı ünlem/soru işareti")
    if uppercase_ratio > 0.25:
        score -= 10
        issues.append("Aşırı büyük harf")
    if re.search(r"\b(??|!!!|\bbedava\b)\b", text):
        score -= 10

    return max(0, min(100, score)), issues


def _score_spam(text: str) -> tuple[int, list[str]]:
    normalized = _normalize(text)
    hits = []
    for pattern in SPAM_PATTERNS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            hits.append(pattern)
    return len(hits), [f"Spam paterni: {pattern}" for pattern in hits]


def _score_hallucination(candidate: PublishCandidate) -> tuple[int, list[str]]:
    text = _normalize(" ".join([candidate.title, candidate.content, candidate.caption, candidate.cta, " ".join(candidate.hooks)]))
    issues: list[str] = []
    score = 0

    if re.search(r"\b\d+(?:[.,]\d+)?%\b", text) or re.search(r"\b\d{2,}\b", text):
        score += 1
        issues.append("Sayısal iddia var")

    if any(re.search(pattern, text) for pattern in HALLUCINATION_PATTERNS):
        score += 1
        issues.append("Abartılı/kanıtsız ifade")

    if score == 0:
        return 0, []
    return score, issues


def _check_links(links: list[str]) -> tuple[int, list[str]]:
    if not links:
        return 100, []
    issues: list[str] = []
    for link in links:
        try:
            resp = requests.get(link, timeout=15, allow_redirects=True)
            if resp.status_code != 200:
                issues.append(f"Link canlı değil: {link} ({resp.status_code})")
        except Exception as exc:
            issues.append(f"Link kontrol hatası: {link} ({exc})")
    if issues:
        return 0, issues
    return 100, []


def evaluate_candidate(candidate: PublishCandidate, voice_pack: dict[str, Any] | None = None) -> CriticReport:
    brand_voice_score, brand_voice_issues = _score_brand_voice(candidate, voice_pack)
    language_score, language_issues = _score_language(" ".join([candidate.content, candidate.caption, candidate.cta, candidate.title]))
    spam_score, spam_issues = _score_spam(" ".join([candidate.content, candidate.caption, candidate.cta, candidate.title]))
    hallucination_score, hallucination_issues = _score_hallucination(candidate)
    link_health_score, link_issues = _check_links(candidate.links)

    overall = round(
        (brand_voice_score * 0.35)
        + (language_score * 0.35)
        + ((100 - min(spam_score * 10, 100)) * 0.10)
        + ((100 - min(hallucination_score * 50, 100)) * 0.10)
        + (link_health_score * 0.10),
        2,
    )

    issues = brand_voice_issues + language_issues + spam_issues + hallucination_issues + link_issues
    passed = (
        brand_voice_score >= 90
        and language_score >= 92
        and spam_score == 0
        and hallucination_score == 0
        and link_health_score == 100
    )
    suggestions = [
        "Hook'u tek fikir etrafında keskinleştir",
        "CTA'yı kısa ve doğal tut",
        "Garanti / kesin kazanç dili kullanma",
        "Kaynağı olmayan istatistikleri çıkar",
    ]
    if passed:
        suggestions = ["Yayınlanabilir", "Auto-gatekeeper geçidi tamam"]

    diagnostics = {
        "brand_voice_text_score": brand_voice_score,
        "language_score": language_score,
        "spam_score": spam_score,
        "hallucination_score": hallucination_score,
        "link_health_score": link_health_score,
    }
    return CriticReport(
        brand_voice=brand_voice_score,
        language=language_score,
        spam=spam_score,
        hallucination=hallucination_score,
        link_health=link_health_score,
        overall=overall,
        passed=passed,
        issues=issues,
        suggestions=suggestions,
        diagnostics=diagnostics,
    )
