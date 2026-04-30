from django.apps import AppConfig


class DjangoAiCommandConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_ai_command"

    def ready(self):
        import django_ai_command.admin
