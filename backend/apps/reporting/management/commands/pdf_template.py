"""Create a new version of the PDF display template (021 T017 support).

A template is a display layout, not a report version: it never changes a value.
An official template needs an approver, and an approved template is not edited;
a changed header is a new version.
"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Max
from django.utils import timezone

from apps.reporting.models import PdfTemplate

User = get_user_model()


class Command(BaseCommand):
    help = "Create a new PDF template version; --official needs --approved-by."

    def add_arguments(self, parser):
        parser.add_argument("--name", dest="name", default="official")
        parser.add_argument("--title", dest="title", default="گزارش نتایج آزمایشگاه")
        parser.add_argument("--subtitle", dest="subtitle", default="")
        parser.add_argument("--footer", dest="footer", default="")
        parser.add_argument("--official", action="store_true", default=False)
        parser.add_argument("--created-by", dest="created_by", default=None)
        parser.add_argument("--approved-by", dest="approved_by", default=None)

    def _user(self, username: str | None, option: str):
        if not username:
            return None
        user = User.objects.filter(username=username).first()
        if user is None:
            raise CommandError(f"Unknown user for {option}: {username}")
        return user

    def handle(self, *args, **options):
        name = (options.get("name") or "official").strip() or "official"
        official = bool(options.get("official"))
        approved_by = self._user(options.get("approved_by"), "--approved-by")
        if official and approved_by is None:
            raise CommandError("An official template requires --approved-by.")
        latest = PdfTemplate.objects.filter(name=name).aggregate(value=Max("version"))["value"]
        template = PdfTemplate.objects.create(
            name=name,
            version=1 if latest is None else latest + 1,
            title=options.get("title") or "گزارش نتایج آزمایشگاه",
            subtitle=options.get("subtitle") or "",
            footer_note=options.get("footer") or "",
            is_official=official,
            approved_by=approved_by,
            approved_at=timezone.now() if official else None,
            created_by=self._user(options.get("created_by"), "--created-by"),
        )
        self.stdout.write(
            f"Template {template.name} v{template.version} "
            f"({'official' if template.is_official else 'draft'}) created."
        )
