"""Unified LLM client for OpenAI (gpt-5-nano), OpenRouter (gpt-oss-20b / Qwen), Ollama, and dry-run mode."""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from asksecure.env_loader import load_dotenv


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    is_dry_run: bool
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0


# Approximate USD per 1M tokens (input, output) for cost accounting
MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gpt-5-nano": (0.05, 0.40),
    "gpt-5-mini": (0.25, 2.00),
    "gpt-5": (1.25, 10.00),
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.4": (2.50, 15.00),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4o-mini": (0.15, 0.60),
    "openai/gpt-oss-20b": (0.03, 0.13),
    "openai/gpt-oss-20b:free": (0.0, 0.0),
    "qwen/qwen-2.5-7b-instruct": (0.04, 0.10),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    low = model.lower().strip()
    in_rate, out_rate = MODEL_PRICING_PER_1M.get(low, (0.10, 0.40))
    return round((prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0, 6)


class LLMClient:
    """Thin adapter supporting OpenAI API, OpenRouter API, Ollama, and dry-run mode."""

    def __init__(
        self,
        *,
        provider: str = "openai",
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout_sec: int = 300,
    ) -> None:
        load_dotenv()
        self.provider = provider.lower()
        self.timeout_sec = timeout_sec

        if self.provider in {"openai", "openai-compat"}:
            self.provider = "openai"
            self.model = model or os.environ.get("ASKSECURE_OPENAI_MODEL", "gpt-5-nano")
            self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
            self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        elif self.provider == "openrouter":
            self.model = model or os.environ.get("ASKSECURE_OPENROUTER_MODEL", "openai/gpt-oss-20b")
            self.base_url = (base_url or os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")).rstrip("/")
            self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        elif self.provider == "ollama":
            self.model = model or os.environ.get("ASKSECURE_PRIMARY_MODEL", "gpt-oss:20b")
            self.base_url = (base_url or os.environ.get("ASKSECURE_OLLAMA_URL", "http://127.0.0.1:11434")).rstrip("/")
            self.api_key = ""
        elif self.provider == "dry-run":
            self.model = model or "deterministic-pipeline-verifier"
            self.base_url = ""
            self.api_key = ""
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    @property
    def is_dry_run(self) -> bool:
        return self.provider == "dry-run"

    def chat(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.0) -> LLMResponse:
        if self.provider == "dry-run":
            return LLMResponse(
                content="[DRY-RUN] Deterministic pipeline verification response.",
                model=self.model,
                provider=self.provider,
                is_dry_run=True,
            )

        if self.provider == "ollama":
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "options": {"temperature": temperature},
            }
            req = urllib.request.Request(
                f"{self.base_url}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body.get("message", {}).get("content", "")
            return LLMResponse(
                content=text,
                model=self.model,
                provider="ollama",
                is_dry_run=False,
                prompt_tokens=int(body.get("prompt_eval_count", 0)),
                completion_tokens=int(body.get("eval_count", 0)),
            )

        # OpenAI or OpenRouter (OpenAI-compatible /chat/completions)
        if not self.api_key:
            env_var = "OPENROUTER_API_KEY" if self.provider == "openrouter" else "OPENAI_API_KEY"
            raise RuntimeError(f"{env_var} is required for provider='{self.provider}'. Set it in .env or environment.")

        safe_sys = system_prompt.encode("utf-8", "replace").decode("utf-8")
        safe_usr = user_prompt.encode("utf-8", "replace").decode("utf-8")
        payload: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": safe_sys},
                {"role": "user", "content": safe_usr},
            ],
        }
        # GPT-5 / o-series reasoning models may reject custom temperature values
        if not _is_fixed_temperature_model(self.model):
            payload["temperature"] = temperature
        elif self.model.lower().split("/")[-1].startswith("gpt-5"):
            payload["reasoning_effort"] = "low"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/asksecure/asksecure"
            headers["X-Title"] = "AskSecure Research"

        for attempt in range(3):
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:500]
                if exc.code in {429, 500, 502, 503, 504} and attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise RuntimeError(f"{self.provider} HTTP {exc.code}: {err_body}") from exc
            except (http.client.RemoteDisconnected, TimeoutError, urllib.error.URLError):
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise
        text = body["choices"][0]["message"]["content"]
        usage = body.get("usage", {})
        p_tok = int(usage.get("prompt_tokens", 0))
        c_tok = int(usage.get("completion_tokens", 0))
        return LLMResponse(
            content=text,
            model=self.model,
            provider=self.provider,
            is_dry_run=False,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            estimated_cost_usd=estimate_cost_usd(self.model, p_tok, c_tok),
        )


def _is_fixed_temperature_model(model: str) -> bool:
    low = model.lower().split("/")[-1]
    return low.startswith(("gpt-5", "o1", "o3", "o4"))
