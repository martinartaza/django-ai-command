from __future__ import annotations

import json

from django.http import JsonResponse
from django.views import View
from django.shortcuts import render
from django.conf import settings
from django.contrib.admin import site

from .introspection import build_models_schema_text
from .llm import get_llm_client, LlmClientError
from .executor import execute_orm_code, UnsafeOrmCodeError


def _get_config() -> dict:
    return getattr(settings, "DJANGO_AI_COMMAND", {})


def _serialize_result(value) -> str:
    """Convert ORM result to a JSON-serializable structure."""
    if hasattr(value, "__iter__") and not isinstance(value, (str, bytes, dict)):
        rows = []
        for item in value:
            if hasattr(item, "__iter__") and isinstance(item, dict):
                rows.append({k: str(v) for k, v in item.items()})
            else:
                rows.append(str(item))
        return rows
    return str(value)


class AiChatView(View):
    """Renders the chat UI inside the Django Admin."""

    def get(self, request):
        config = _get_config()
        context = {
            **admin_context(request),
            "provider": config.get("provider", "unknown"),
            "safe_mode": config.get("safe_mode", True),
        }
        return render(request, "django_ai_command/ai_chat.html", context)


class AiAskView(View):
    """Receives a question via POST and returns the ORM result as JSON."""

    def post(self, request):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "JSON inválido."}, status=400)

        question = (body.get("question") or "").strip()
        if not question:
            return JsonResponse({"error": "La pregunta no puede estar vacía."}, status=400)

        config = _get_config()
        provider = config.get("provider", "")
        api_key = config.get("api_key", "")
        safe_mode = config.get("safe_mode", True)

        try:
            llm = get_llm_client(
                provider=provider,
                api_key=api_key,
                **{k: v for k, v in config.items() if k not in ("provider", "api_key", "safe_mode")},
            )
        except LlmClientError as e:
            return JsonResponse({"error": str(e)}, status=500)

        schema_text = build_models_schema_text()

        try:
            llm_resp = llm.generate_orm_code(schema_text=schema_text, question=question)
        except LlmClientError as e:
            return JsonResponse({"error": f"Error LLM: {e}"}, status=502)

        try:
            exec_result = execute_orm_code(code=llm_resp.code, safe_mode=safe_mode)
        except UnsafeOrmCodeError as e:
            return JsonResponse({
                "error": str(e),
                "code": llm_resp.code,
            }, status=400)

        return JsonResponse({
            "code": exec_result.code,
            "result": _serialize_result(exec_result.value),
        })


def admin_context(request) -> dict:
    """Minimal context needed for admin base template."""
    return {
        "has_permission": site.has_permission(request),
        "site_header": getattr(site, "site_header", "Django Administration"),
        "site_title": getattr(site, "site_title", "Django site admin"),
        "title": "AI Assistant",
    }
