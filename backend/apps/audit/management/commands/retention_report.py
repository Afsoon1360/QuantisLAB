"""Print samples eligible for legal redaction (read-only)."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.audit.services.retention import retention_report


class Command(BaseCommand):
    help = "List samples eligible for legal redaction (read-only; never deletes)."

    def add_arguments(self, parser):
        parser.add_argument("--as-of", dest="as_of", default=None)
        parser.add_argument("--data-kind", dest="data_kind", default=None)

    def handle(self, *args, **options):
        rows = retention_report(
            as_of=options.get("as_of"), data_kind=options.get("data_kind")
        )
        if not rows:
            self.stdout.write("No eligible records.")
            return
        self.stdout.write("reception_number\taccepted_at\tpersonal_fields")
        for row in rows:
            sample = row["sample"]
            fields = ",".join(row["personal_fields"])
            self.stdout.write(
                f"{sample.reception_number}\t{sample.accepted_at.isoformat()}\t{fields}"
            )