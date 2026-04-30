from __future__ import annotations

from django.apps import apps
from django.db import models


def _field_type_name(field: models.Field) -> str:
    return field.__class__.__name__


def _relation_info(field: models.Field) -> str | None:
    if isinstance(field, models.ForeignKey):
        return f"FK -> {field.related_model._meta.label} (on_delete={field.remote_field.on_delete.__name__})"
    if isinstance(field, models.OneToOneField):
        return f"OneToOne -> {field.related_model._meta.label}"
    if isinstance(field, models.ManyToManyField):
        return f"M2M -> {field.related_model._meta.label}"
    return None


def build_models_schema_text() -> str:
    """
    Build a descriptive schema text for all registered models.

    Includes:
    - app label and model name
    - fields and their types
    - relations (FK/M2M/O2O)
    """
    lines: list[str] = []

    for model in sorted(apps.get_models(), key=lambda m: m._meta.label_lower):
        opts = model._meta
        lines.append(f"Model: {opts.label}  (db_table={opts.db_table})")

        # Fields
        for field in opts.get_fields():
            # Skip reverse relations; keep only concrete fields and M2M declared on model.
            if field.auto_created and not field.concrete:
                continue

            try:
                name = field.name
            except Exception:
                continue

            # Relationship
            rel = None
            if isinstance(field, (models.ForeignKey, models.OneToOneField, models.ManyToManyField)):
                rel = _relation_info(field)

            null = getattr(field, "null", False)
            blank = getattr(field, "blank", False)
            primary_key = getattr(field, "primary_key", False)

            extras = []
            if primary_key:
                extras.append("pk")
            if null:
                extras.append("null")
            if blank:
                extras.append("blank")
            if getattr(field, "unique", False):
                extras.append("unique")

            extras_str = f" ({', '.join(extras)})" if extras else ""

            if rel:
                lines.append(f"  - {name}: {_field_type_name(field)} -> {rel}{extras_str}")
            else:
                lines.append(f"  - {name}: {_field_type_name(field)}{extras_str}")

        lines.append("")  # spacer

    return "\n".join(lines).strip()

