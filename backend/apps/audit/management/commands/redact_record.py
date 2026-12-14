"""Legally redact identity fields of one sample (requires --confirm)."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.audit.services.retention import AuditError, redact_record as do_redact

User = get_user_model()


class Command(BaseCommand):
    help = "Redact identity fields of one sample; scientific data is preserved."

    def add_arguments(self, parser):
        parser.add_argument("sample_id", nargs="?", type=int)
        parser.add_argument("--sample", "--sample-id", dest="sample_id_opt", type=int, default=None)
        parser.add_argument("--reason", dest="reason", default="")
        parser.add_argument("--confirm", action="store_true", default=False)
        parser.add_argument("--actor", dest="actor", default=None)

    def handle(self, *args, **options):
        if not options.get("confirm"):
            raise CommandError("Confirmation required: pass --confirm.")
        reason = (options.get("reason") or "").strip()
        if not reason:
            raise CommandError("Reason required: pass --reason.")
        sample_id = options.get("sample_id") or options.get("sample_id_opt")
        if sample_id is None:
            raise CommandError("Sample id required.")
        actor = None
        username = options.get("actor")
        if username:
            actor = User.objects.filter(username=username).first()
        try:
            request = do_redact(
                sample_id=sample_id,
                reason=reason,
                actor=actor,
                confirm=True,
            )
        except AuditError as exc:
            if exc.code == "already_redacted":
                self.stdout.write("قبلاً انجام شده.")
                return
            raise CommandError(f"{exc.code}: {exc.message}") from exc
        self.stdout.write(
            f"Redacted sample {request.sample_id}: {request.result}"
        )