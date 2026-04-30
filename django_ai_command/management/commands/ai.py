from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from django_ai_command.executor import execute_orm_code, UnsafeOrmCodeError
from django_ai_command.introspection import build_models_schema_text
from django_ai_command.llm import get_llm_client, LlmClientError
from django_ai_command.utils import get_ai_command_settings, format_result


class Command(BaseCommand):
    help = "Consulta la base de datos usando lenguaje natural (LLM + Django ORM)."

    def add_arguments(self, parser):
        parser.add_argument("question", type=str, help="Pregunta en lenguaje natural")
        parser.add_argument(
            "--unsafe",
            action="store_true",
            help="Permite potencialmente operaciones de escritura (requiere confirmación)",
        )

    def handle(self, *args, **options):
        question: str = options["question"]
        unsafe: bool = bool(options.get("unsafe", False))

        cfg = get_ai_command_settings()
        safe_mode = cfg.safe_mode and (not unsafe)

        schema_text = build_models_schema_text()

        try:
            llm = get_llm_client(cfg.provider, cfg.api_key)
            llm_resp = llm.generate_orm_code(schema_text=schema_text, question=question)
        except LlmClientError as e:
            raise CommandError(str(e)) from e

        code = (llm_resp.code or "").strip()
        if not code:
            raise CommandError("El LLM devolvió código vacío.")

        self.stdout.write(self.style.NOTICE("Código generado (ORM):"))
        self.stdout.write(code)
        self.stdout.write("")

        if not safe_mode:
            confirm = input(
                "safe_mode=False. ¿Confirmás ejecutar este código? (yes/no): "
            ).strip().lower()
            if confirm not in ("y", "yes"):
                self.stdout.write("Cancelado.")
                return

        try:
            exec_result = execute_orm_code(
                code=code,
                safe_mode=safe_mode,
                require_confirm=False,
            )
        except UnsafeOrmCodeError as e:
            raise CommandError(f"Bloqueado por seguridad: {e}") from e

        self.stdout.write(self.style.SUCCESS("Resultado:"))
        self.stdout.write(format_result(exec_result.value))

