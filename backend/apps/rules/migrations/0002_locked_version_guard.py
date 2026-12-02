"""Database-level immutability for approved/retired rule versions (T030).

The application guard in ``VersionedRule.save`` can be bypassed by a raw ``UPDATE``,
a shell or a future admin; the trigger closes that path in PostgreSQL. SQLite (the
offline verification engine) has no triggers here, so the application guard is the
only layer there — the migration is a no-op on non-PostgreSQL vendors.

Allowed on a locked row: ``status`` (approved↔retired only), ``retired_at``,
``approved_at``, ``approved_by_id``, ``updated_at`` and ``execution_mode`` (a run
policy changed only through the audited service). Everything else raises.
"""
from __future__ import annotations

from django.db import migrations

TABLES = ("rules_methodversion", "rules_qcruleversion", "rules_correctionruleversion")

FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION rules_guard_locked_version() RETURNS trigger AS $$
BEGIN
  IF OLD.status IN ('approved', 'retired') THEN
    IF TG_OP = 'DELETE' THEN
      RAISE EXCEPTION 'locked rule version %% cannot be deleted', OLD.id;
    END IF;
    IF (to_jsonb(NEW) - 'status' - 'retired_at' - 'updated_at' - 'approved_at' - 'approved_by_id' - 'execution_mode')
       <> (to_jsonb(OLD) - 'status' - 'retired_at' - 'updated_at' - 'approved_at' - 'approved_by_id' - 'execution_mode') THEN
      RAISE EXCEPTION 'locked rule version %% is immutable; create a new draft', OLD.id;
    END IF;
    IF NEW.status NOT IN ('approved', 'retired') THEN
      RAISE EXCEPTION 'locked rule version %% cannot leave approved/retired', OLD.id;
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""


def install_trigger(schema_editor) -> None:
    schema_editor.execute(FUNCTION_SQL)
    for table in TABLES:
        schema_editor.execute(
            f"DROP TRIGGER IF EXISTS {table}_locked_guard ON {table};"
        )
        schema_editor.execute(
            f"CREATE TRIGGER {table}_locked_guard "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION rules_guard_locked_version();"
        )


def remove_trigger(schema_editor) -> None:
    for table in TABLES:
        schema_editor.execute(f"DROP TRIGGER IF EXISTS {table}_locked_guard ON {table};")
    schema_editor.execute("DROP FUNCTION IF EXISTS rules_guard_locked_version();")


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    install_trigger(schema_editor)


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    remove_trigger(schema_editor)


class Migration(migrations.Migration):
    dependencies = [
        ("rules", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
