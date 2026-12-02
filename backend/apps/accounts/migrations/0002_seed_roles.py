"""Create the three fixed role groups (009 FR-001).

The names are repeated literally on purpose: a data migration must not depend on
application code that may change later. ``apps.accounts.roles.ensure_roles_exist``
remains the runtime helper.
"""
from __future__ import annotations

from django.db import migrations

ROLE_NAMES = ("operator", "technical_manager", "admin")


def seed_roles(apps, schema_editor):
    group_model = apps.get_model("auth", "Group")
    for name in ROLE_NAMES:
        group_model.objects.get_or_create(name=name)


def unseed_roles(apps, schema_editor):
    """Groups are never removed automatically: accounts may still reference them."""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_roles, unseed_roles),
    ]
