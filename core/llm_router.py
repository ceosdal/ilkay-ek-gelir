from __future__ import annotations

import ast
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from pydantic import BaseModel, Field


REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = REPO_ROOT / "state"
OUTPUT_DIR = REPO_ROOT / "output"


class LLMProviderError(RuntimeError):
    """Raised when a provider cannot complete a request."""


class LLMCallRecord(BaseModel):
    provider: str
    model: str
    success: bool
    duration_ms: int
    input_tokens_est: int = 0
    output_tokens_est: int = 0
    repaired: bool = False
    attempt: int = 1
    error: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class RouterResponse(BaseModel):
    text: str
    data: dict[str, Any] | None = None
    provider: str
    model: str
    repaired: bool = False
    trace: list[LLMCallRecord] = Field(default_factory=list)


class LLMRouter:
    """Zero-cost first multi-provider router with failover and JSON repair."""

    def __init__(self, trace_dir: Path | None = None) -> None:
        self.trace_dir = trace_dir or (STATE_DIR / "llm_traces")
        self.output_trace_dir = OUTPUT_DIR / "llm_traces"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "ilkay-ek-gelir/1.0"})
        self.providers = self._provider_chain()

    @classmethod
    def from_env(cls) -> "LLMRouter":
        return cls()

    def _provider_chain(self) -> list[tuple[str, str]]:
        chain: list[tuple[str, str]] = []
        gemini = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        groq = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant").strip()
        openrouter = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-small-3.1-24b-instruct:free").strip()
        ollama = os.getenv("OLLAMA_MODEL", "llama3.1").strip()

        chain.append(("gemini", gemini))
        chain.append(("groq", groq))
        chain.append(("openrouter", openrouter))
        chain.append(("ollama", ollama))
        return chain

    def _append_trace(self, record: LLMCallRecord) -> None:
        for folder in [self.trace_dir, self.output_trace_dir]:
            folder.mkdir(parents=True, exist_ok=True)
            day_file = folder / f"llm_calls_{datetime.utcnow().date().isoformat()}.jsonl"
            with day_file.open("a", encoding="utf-8") as handle:
                handle.write(record.model_dump_json(ensure_ascii=False) + "\n")

    def _estimate_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def _strip_wrappers(self, text: str) -> str:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json|JSON)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        if cleaned.lower().startswith("json:"):
            cleaned = cleaned[5:].strip()
        return cleaned.strip()

    def _extract_json_candidate(self, text: str) -> str:
        cleaned = self._strip_wrappers(text)
        first_curly = cleaned.find("{")
        first_square = cleaned.find("[")
        starts = [idx for idx in [first_curly, first_square] if idx != -1]
        if not starts:
            return cleaned
        start = min(starts)
        cleaned = cleaned[start:]
        end_curly = cleaned.rfind("}")
        end_square = cleaned.rfind("]")
        end = max(end_curly, end_square)
        if end != -1:
            cleaned = cleaned[: end + 1]
        cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
        return cleaned.strip()

    def _repair_json_locally(self, text: str) -> str:
        candidate = self._extract_json_candidate(text)
        candidate = candidate.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
        candidate = re.sub(r"^```.*?$", "", candidate, flags=re.MULTILINE)
        candidate = re.sub(r",(\s*[}\]])", r"\1", candidate)
        return candidate.strip()

    def _parse_json(self, text: str) -> dict[str, Any] | None:
        candidate = self._repair_json_locally(text)
        if not candidate:
            return None
        try:
            data = json.loads(candidate)
            return data if isinstance(data, dict) else {"data": data}
        except Exception:
            pass
        try:
            data = ast.literal_eval(candidate)
            if isinstance(data, dict):
                return data
            return {"data": data}
        except Exception:
            return None

    def _log_call(self, provider: str, model: str, prompt: str, response: str, duration_ms: int, success: bool, attempt: int, repaired: bool = False, error: str | None = None) -> LLMCallRecord:
        record = LLMCallRecord(
            provider=provider,
            model=model,
            success=success,
            duration_ms=duration_ms,
            input_tokens_est=self._estimate_tokens(prompt),
            output_tokens_est=self._estimate_tokens(response),
            repaired=repaired,
            attempt=attempt,
            error=error,
        )
        self._append_trace(record)
        return record

    def _request_gemini(self, prompt: str, system_prompt: str | None, temperature: float, max_output_tokens: int, model: str) -> str:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise LLMProviderError("GEMINI_API_KEY missing")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_output_tokens},
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        resp = self.session.post(url, json=payload, timeout=60)
        if resp.status_code >= 400:
            raise LLMProviderError(f"Gemini HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _request_groq(self, prompt: str, system_prompt: str | None, temperature: float, max_output_tokens: int, model: str) -> str:
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise LLMProviderError("GROQ_API_KEY missing")
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_output_tokens,
        }
        resp = self.session.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code >= 400:
            raise LLMProviderError(f"Groq HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _request_openrouter(self, prompt: str, system_prompt: str | None, temperature: float, max_output_tokens: int, model: str) -> str:
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            raise LLMProviderError("OPENROUTER_API_KEY missing")
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.getenv("OPENROUTER_REFERER", "https://github.com/ceosdal/ilkay-ek-gelir"),
            "X-Title": os.getenv("OPENROUTER_TITLE", "ilkay-ek-gelir"),
        }
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_output_tokens,
        }
        resp = self.session.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code >= 400:
            raise LLMProviderError(f"OpenRouter HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _request_ollama(self, prompt: str, system_prompt: str | None, temperature: float, max_output_tokens: int, model: str) -> str:
        host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        url = f"{host}/api/chat"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {"model": model, "messages": messages, "stream": False, "options": {"temperature": temperature, "num_predict": max_output_tokens}}
        resp = self.session.post(url, json=payload, timeout=60)
        if resp.status_code >= 400:
            raise LLMProviderError(f"Ollama HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        if isinstance(data, dict) and "message" in data:
            return data["message"].get("content", "")
        return str(data)

    def _call_provider(self, provider: str, model: str, prompt: str, system_prompt: str | None, temperature: float, max_output_tokens: int) -> str:
        if provider == "gemini":
            return self._request_gemini(prompt, system_prompt, temperature, max_output_tokens, model)
        if provider == "groq":
            return self._request_groq(prompt, system_prompt, temperature, max_output_tokens, model)
        if provider == "openrouter":
            return self._request_openrouter(prompt, system_prompt, temperature, max_output_tokens, model)
        if provider == "ollama":
            return self._request_ollama(prompt, system_prompt, temperature, max_output_tokens, model)
        raise LLMProviderError(f"Unknown provider: {provider}")

    def _repair_prompt(self, bad_json: str, schema_hint: str | None = None) -> str:
        hint = schema_hint or "gecerli JSON nesnesi"
        return (
            "Asagidaki metni sadece gecerli JSON olarak duzelt. "
            f"Sadece {hint} dondur. Aciklama yazma.\n\n"
            f"{bad_json}"
        )

    def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        *,
        expect_json: bool = False,
        schema_hint: str | None = None,
        temperature: float = 0.4,
        max_output_tokens: int = 1400,
        max_provider_retries: int = 2,
    ) -> RouterResponse:
        trace: list[LLMCallRecord] = []
        last_error: str | None = None

        for provider, model in self.providers:
            if provider == "gemini" and not os.getenv("GEMINI_API_KEY", "").strip():
                continue
            if provider == "groq" and not os.getenv("GROQ_API_KEY", "").strip():
                continue
            if provider == "openrouter" and not os.getenv("OPENROUTER_API_KEY", "").strip():
                continue

            attempt_prompt = prompt
            attempt_system = system_prompt
            for attempt in range(1, max_provider_retries + 1):
                started = time.perf_counter()
                try:
                    raw = self._call_provider(provider, model, attempt_prompt, attempt_system, temperature, max_output_tokens)
                    duration_ms = int((time.perf_counter() - started) * 1000)
                    record = self._log_call(provider, model, attempt_prompt, raw, duration_ms, True, attempt)
                    trace.append(record)

                    if not expect_json:
                        return RouterResponse(text=raw, data=None, provider=provider, model=model, trace=trace)

                    parsed = self._parse_json(raw)
                    if parsed is not None:
                        return RouterResponse(text=raw, data=parsed, provider=provider, model=model, repaired=attempt > 1, trace=trace)

                    repaired_text = self._repair_json_locally(raw)
                    parsed = self._parse_json(repaired_text)
                    if parsed is not None:
                        repaired_record = self._log_call(provider, model, attempt_prompt, repaired_text, 0, True, attempt, repaired=True)
                        trace.append(repaired_record)
                        return RouterResponse(text=repaired_text, data=parsed, provider=provider, model=model, repaired=True, trace=trace)

                    attempt_prompt = self._repair_prompt(raw, schema_hint=schema_hint)
                    attempt_system = "You are a JSON repair assistant. Return only valid JSON."
                    continue
                except Exception as exc:
                    duration_ms = int((time.perf_counter() - started) * 1000)
                    last_error = str(exc)
                    trace.append(self._log_call(provider, model, attempt_prompt, "", duration_ms, False, attempt, error=last_error))
                    break

        raise LLMProviderError(last_error or "All providers exhausted")

    def generate_text(self, prompt: str, system_prompt: str | None = None, *, temperature: float = 0.7, max_output_tokens: int = 1200) -> RouterResponse:
        return self.complete(
            prompt,
            system_prompt=system_prompt,
            expect_json=False,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    def generate_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        *,
        schema_hint: str | None = None,
        temperature: float = 0.2,
        max_output_tokens: int = 1200,
    ) -> RouterResponse:
        return self.complete(
            prompt,
            system_prompt=system_prompt,
            expect_json=True,
            schema_hint=schema_hint,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def router() -> LLMRouter:
    return LLMRouter.from_env()
