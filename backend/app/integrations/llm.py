import json
import logging
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.core.security import decrypt_secret, is_safe_external_url

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    tokens_used: int = 0
    estimated_cost_usd: float = 0.0


def wrap_untrusted_content(label: str, content: str) -> str:
    """Delimit untrusted invoice/retrieved content to mitigate prompt injection."""
    safe = (content or "").replace("</untrusted_document>", "[/untrusted_document]")
    return f'<untrusted_document source="{label}">\n{safe[:18000]}\n</untrusted_document>'


def extract_json_object(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fenced:
        cleaned = fenced.group(1)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(cleaned[start : end + 1])
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
    return None


class MultiProviderLLM:
    """Configurable AI adapter supporting Gemini, OpenRouter, OpenAI-compatible endpoints, and local models."""

    def get_configured_providers(self, db=None) -> list[dict[str, Any]]:
        providers: list[dict[str, Any]] = []

        # Environment-level configured providers
        if settings.gemini_api_key:
            providers.append(
                {
                    "key": "gemini",
                    "model": settings.gemini_model,
                    "api_key": settings.gemini_api_key,
                    "base_url": "https://generativelanguage.googleapis.com/v1beta",
                    "timeout": settings.ai_request_timeout_seconds,
                    "max_tokens": settings.ai_max_tokens,
                    "retries": settings.ai_max_retries,
                }
            )
        if settings.openrouter_api_key:
            providers.append(
                {
                    "key": "openrouter",
                    "model": settings.openrouter_model,
                    "api_key": settings.openrouter_api_key,
                    "base_url": settings.openrouter_base_url,
                    "timeout": settings.ai_request_timeout_seconds,
                    "max_tokens": settings.ai_max_tokens,
                    "retries": settings.ai_max_retries,
                }
            )
        if settings.openai_compat_api_key and settings.openai_compat_base_url:
            providers.append(
                {
                    "key": "openai_compat",
                    "model": settings.openai_compat_model,
                    "api_key": settings.openai_compat_api_key,
                    "base_url": settings.openai_compat_base_url,
                    "timeout": settings.ai_request_timeout_seconds,
                    "max_tokens": settings.ai_max_tokens,
                    "retries": settings.ai_max_retries,
                }
            )
        if settings.local_llm_base_url:
            providers.append(
                {
                    "key": "local",
                    "model": settings.local_llm_model,
                    "api_key": "local-unused",
                    "base_url": settings.local_llm_base_url,
                    "timeout": settings.ai_request_timeout_seconds,
                    "max_tokens": settings.ai_max_tokens,
                    "retries": settings.ai_max_retries,
                }
            )

        # Merge DB-stored admin overrides if present
        if db is not None:
            from sqlalchemy import select

            from app.models.platform import ProviderConfiguration

            rows = db.scalars(
                select(ProviderConfiguration)
                .where(ProviderConfiguration.is_enabled.is_(True))
                .order_by(ProviderConfiguration.priority)
            ).all()
            existing_keys = {p["key"] for p in providers}
            for row in rows:
                if row.provider_key not in {"gemini", "openrouter", "openai_compat", "local"}:
                    continue
                if row.encrypted_api_key:
                    try:
                        api_key = decrypt_secret(row.encrypted_api_key)
                    except ValueError:
                        continue
                    entry = {
                        "key": row.provider_key,
                        "model": row.model_name or settings.gemini_model,
                        "api_key": api_key,
                        "base_url": row.base_url or (
                            settings.openrouter_base_url if row.provider_key == "openrouter" else None
                        ),
                        "timeout": row.timeout_seconds,
                        "max_tokens": row.max_tokens,
                        "retries": row.retry_limit,
                    }
                    if row.provider_key in existing_keys:
                        providers = [entry if p["key"] == row.provider_key else p for p in providers]
                    else:
                        providers.append(entry)

        # Sort preferred default first
        pref = settings.ai_default_provider
        if pref and pref != "none":
            providers.sort(key=lambda p: 0 if p["key"] == pref else 1)
        return providers

    def is_available(self, db=None) -> bool:
        return len(self.get_configured_providers(db)) > 0

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        db=None,
        max_tokens: int | None = None,
    ) -> LLMResponse | None:
        providers = self.get_configured_providers(db)
        if not providers:
            return None

        for cfg in providers:
            for attempt in range(cfg["retries"] + 1):
                try:
                    if cfg["key"] == "gemini":
                        return await self._call_gemini(cfg, system_prompt, user_prompt, max_tokens)
                    return await self._call_openai_compat(cfg, system_prompt, user_prompt, max_tokens)
                except Exception as exc:
                    logger.warning(
                        "AI provider %s failed (attempt %d): %s",
                        cfg["key"],
                        attempt + 1,
                        type(exc).__name__,
                    )
        return None

    async def _call_gemini(
        self,
        cfg: dict[str, Any],
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None,
    ) -> LLMResponse:
        url = f"{cfg['base_url']}/models/{cfg['model']}:generateContent?key={cfg['api_key']}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": max_tokens or cfg["max_tokens"],
            },
        }
        async with httpx.AsyncClient(timeout=cfg["timeout"]) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        usage = data.get("usageMetadata", {})
        tokens = int(usage.get("totalTokenCount", 0))
        return LLMResponse(
            text=text,
            provider="gemini",
            model=cfg["model"],
            tokens_used=tokens,
            estimated_cost_usd=round(tokens * 0.0000003, 6),
        )

    async def _call_openai_compat(
        self,
        cfg: dict[str, Any],
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None,
    ) -> LLMResponse:
        base = (cfg.get("base_url") or "").rstrip("/")
        if not base:
            raise ValueError("Missing base URL")
        if cfg["key"] != "local" and not is_safe_external_url(base):
            raise ValueError("Provider base URL blocked by SSRF check.")
        url = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": cfg["model"],
            "temperature": 0.1,
            "max_tokens": max_tokens or cfg["max_tokens"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=cfg["timeout"]) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        tokens = int(data.get("usage", {}).get("total_tokens", 0))
        return LLMResponse(
            text=text,
            provider=cfg["key"],
            model=cfg["model"],
            tokens_used=tokens,
            estimated_cost_usd=round(tokens * 0.0000006, 6),
        )

    async def health_check(self, db=None) -> list[dict[str, Any]]:
        providers = self.get_configured_providers(db)
        if not providers:
            return [
                {
                    "provider": "none",
                    "configured": False,
                    "status": "unconfigured",
                    "detail": "No AI provider credentials configured. Deterministic calculation, OCR (when installed), and rule-based verification remain operational.",
                }
            ]
        return [
            {
                "provider": p["key"],
                "model": p["model"],
                "configured": True,
                "status": "configured",
                "detail": "Credentials loaded. Run a live prompt test from admin panel to verify remote connectivity.",
            }
            for p in providers
        ]


llm_client = MultiProviderLLM()
