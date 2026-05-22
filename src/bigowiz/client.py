"""OpenAI-compatible client wrapper, configurable per-environment.

Defaults align with Xiaomi MiMo Orbit's hosted endpoint expectations, but any
OpenAI-compat server (vLLM, SGLang, llama.cpp server, OpenRouter) works by
overriding ``MIMO_BASE_URL``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

DEFAULT_MODEL = "XiaomiMiMo/MiMo-7B-RL"
DEFAULT_BASE_URL = "https://api.mimo.xiaomi.com/v1"


@dataclass
class ClientConfig:
    """Static configuration for an LLM client."""

    api_key: str
    base_url: str
    model: str
    temperature: float = 0.0
    seed: int = 42

    @classmethod
    def from_env(cls) -> ClientConfig:
        return cls(
            api_key=os.environ.get("MIMO_API_KEY", "missing"),
            base_url=os.environ.get("MIMO_BASE_URL", DEFAULT_BASE_URL),
            model=os.environ.get("MIMO_MODEL", DEFAULT_MODEL),
            temperature=float(os.environ.get("MIMO_TEMPERATURE", "0.0")),
            seed=int(os.environ.get("MIMO_SEED", "42")),
        )


class MyClient:
    """Thin OpenAI-compat wrapper.

    Subclassed by ``FakeClient`` in tests so the full pipeline runs offline.
    """

    def __init__(self, config: ClientConfig | None = None) -> None:
        self.config = config or ClientConfig.from_env()
        self._oa = OpenAI(api_key=self.config.api_key, base_url=self.config.base_url)

    def chat(self, messages: list[dict[str, str]], **overrides: Any) -> str:
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "seed": self.config.seed,
            "response_format": {"type": "json_object"},
        }
        kwargs.update(overrides)
        resp = self._oa.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""
