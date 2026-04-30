from __future__ import annotations

from django.urls import path

from .views import AiChatView, AiAskView

app_name = "django_ai_command"

urlpatterns = [
    path("ai-assistant/", AiChatView.as_view(), name="ai_chat"),
    path("ai-assistant/ask/", AiAskView.as_view(), name="ai_ask"),
]


