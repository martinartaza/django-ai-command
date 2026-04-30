from __future__ import annotations

from django.contrib import admin
from django.urls import path

from .views import AiChatView, AiAskView
from django.conf import settings


class AiCommandAdminSite:
    def get_urls(self):
        return [
            path(
                "ai-assistant/",
                admin.site.admin_view(AiChatView.as_view()),
                name="ai_assistant_chat",
            ),
            path(
                "ai-assistant/ask/",
                admin.site.admin_view(AiAskView.as_view()),
                name="ai_assistant_ask",
            ),
        ]


_original_get_urls = admin.site.__class__.get_urls


def _patched_get_urls(self):
    return AiCommandAdminSite().get_urls() + _original_get_urls(self)


admin.site.__class__.get_urls = _patched_get_urls


# ── Inject context into every admin page ──────────────────────────────────────
# This makes {{ ai_assistant_enabled }} available in every admin template,
# including our overridden admin/base_site.html which renders the floating button.
_original_each_context = admin.site.__class__.each_context


def _patched_each_context(self, request):
    config = getattr(settings, "DJANGO_AI_COMMAND", {})
    admin_prefix = config.get("admin_prefix", "admin")
    ctx = _original_each_context(self, request)
    ctx["ai_assistant_enabled"] = True
    ctx["ai_assistant_ask_url"] = f"/{admin_prefix}/ai-assistant/ask/"
    ctx["admin_prefix"] = admin_prefix
    return ctx


admin.site.__class__.each_context = _patched_each_context
