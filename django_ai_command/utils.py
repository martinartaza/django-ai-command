from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.conf import settings


@dataclass(frozen=True)
class AiCommandSettings:
    provider: str
    api_key: str
    safe_mode: bool
    base_url: str


def get_ai_command_settings() -> AiCommandSettings:
    cfg: dict[str, Any] = getattr(settings, "DJANGO_AI_COMMAND", {}) or {}
    provider = str(cfg.get("provider", "gemini"))
    api_key = str(cfg.get("api_key", "") or "")
    safe_mode = bool(cfg.get("safe_mode", True))
    base_url = str(cfg.get("base_url", "") or "")

    return AiCommandSettings(
        provider=provider,
        api_key=api_key,
        safe_mode=safe_mode,
        base_url=base_url
    )


def format_result(value: Any) -> str:
    # Keep output readable in terminal for common Django objects.
    try:
        from django.db.models.query import QuerySet

        if isinstance(value, QuerySet):
            return "\n".join(str(x) for x in value[:50]) + (
                "\n... (truncated)" if value.count() > 50 else ""
            )
    except Exception:
        pass

    if isinstance(value, (list, tuple)):
        if len(value) > 50:
            head = value[:50]
            return f"{head}\n... (truncated, total={len(value)})"
        return str(value)

    return str(value)

