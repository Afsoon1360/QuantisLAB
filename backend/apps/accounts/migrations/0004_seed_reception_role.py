"""Create the fixed reception role group (025 FR-001, spec §11)."""
from __future__ import annotations

from django.db import migrations


def seed_reception(apps, schema_editor):
    group_model = apps.get_model("auth", "Group")
    group_model.objects.get_or_create(name="reception")


def unseed_reception(apps, schema_editor):
    """Groups are never removed automatically: accounts may still reference them."""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_authevent"),
    ]

    operations = [
        migrations.RunPython(seed_reception, unseed_reception),
    ]
