from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from langchain_core.messages import SystemMessage, HumanMessage


@dataclass(frozen=True)
class LlmResponse:
    code: str


class LlmClientError(RuntimeError):
    pass


SYSTEM_PROMPT = (
    "You are a Django ORM expert.\n"
    "Return ONLY valid Python code (no markdown, no explanations).\n"
    "The code MUST define a variable named `result` with the final value.\n"
    "CRITICAL: Do NOT use import statements. NEVER write 'import' or 'from X import Y'.\n"
    "All models are already available in the execution context by their name.\n"
    "Example: use `User.objects.count()` directly, never `from django.contrib.auth.models import User`.\n"
    "Use ONLY Django ORM read operations (.filter, .exclude, .annotate, .values, "
    ".values_list, .aggregate, .count, .exists, .order_by, .distinct, .first, "
    ".last, slicing, .select_related, .prefetch_related).\n"
    "Do NOT use create/update/delete/save/raw/extra/execute.\n"
)


class BaseLlmClient(ABC):
    """
    Base class for all LLM providers.
    Subclasses only need to implement `_build_llm()`.
    """

    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise LlmClientError("Falta api_key en config DJANGO_AI_COMMAND.")
        self.api_key = api_key
        self.model = model

    @abstractmethod
    def _build_llm(self):
        """Return a LangChain chat model instance."""
        ...

    def generate_orm_code(self, schema_text: str, question: str) -> LlmResponse:
        human_prompt = (
            "PROJECT MODELS SCHEMA:\n"
            f"{schema_text}\n\n"
            "QUESTION:\n"
            f"{question}\n\n"
            "Write Python ORM code now."
        )

        llm = self._build_llm()
        msg = llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=human_prompt),
        ])

        content = self._clean_response(msg.content or "")
        return LlmResponse(code=content)

    def _clean_response(self, content: str) -> str:
        content = content.strip()
        if content.startswith("```"):
            content = content.strip("`")
            content = content.replace("python\n", "", 1)
        # Eliminar cualquier línea que sea import
        lines = content.strip().splitlines()
        lines = [l for l in lines if not l.strip().startswith(("import ", "from "))]
        return "\n".join(lines).strip()


class GeminiLlmClient(BaseLlmClient):

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        super().__init__(api_key=api_key, model=model)

    def _build_llm(self):
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=self.model,
            google_api_key=self.api_key,
            temperature=0.0,
        )


class DeepSeekLlmClient(BaseLlmClient):

    def __init__(self, api_key: str, model: str = "deepseek-chat", base_url: str = "https://api.deepseek.com"):
        super().__init__(api_key=api_key, model=model)
        self.base_url = base_url

    def _build_llm(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=self.model,
            api_key=self.api_key,
            base_url=self.base_url,
            temperature=0.0,
        )

class GroqLlmClient(BaseLlmClient):

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        super().__init__(api_key=api_key, model=model)

    def _build_llm(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=self.model,
            api_key=self.api_key,
            base_url="https://api.groq.com/openai/v1",
            temperature=0.0,
        )

class OpenAiLlmClient(BaseLlmClient):

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        super().__init__(api_key=api_key, model=model)

    def _build_llm(self):
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=self.model,
            api_key=self.api_key,
            temperature=0.0,
        )


class AnthropicLlmClient(BaseLlmClient):

    def __init__(self, api_key: str, model: str = "claude-haiku-4-5-20251001"):
        super().__init__(api_key=api_key, model=model)

    def _build_llm(self):
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=self.model,
            anthropic_api_key=self.api_key,
            temperature=0.0,
        )


def get_llm_client(provider: str, api_key: str, **kwargs) -> BaseLlmClient:
    provider = (provider or "").lower().strip()

    if provider in ("gemini", "google", "google-genai"):
        return GeminiLlmClient(api_key=api_key)

    if provider == "deepseek":
        base_url = kwargs.get("base_url", "https://api.deepseek.com")
        return DeepSeekLlmClient(api_key=api_key, base_url=base_url)

    if provider == "groq":
        return GroqLlmClient(api_key=api_key)

    if provider in ("openai",):
        return OpenAiLlmClient(api_key=api_key)

    if provider in ("anthropic", "claude"):
        return AnthropicLlmClient(api_key=api_key)

    raise LlmClientError(f"Provider no soportado: '{provider}'. Opciones: gemini, deepseek, groq, openai, anthropic.")