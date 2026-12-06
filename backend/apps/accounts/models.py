"""Append-only traces for role changes and rejected access (009 FR-006, FR-008).

Neither model has an update or delete path in the application: a correction is a new
row. Actor and target keep a username snapshot next to the nullable FK, so a deleted
account can never erase who did what (spec edge case: deleting a user must not remove
the trace).
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from .roles import ROLE_CHOICES


class AppendOnlyError(ValueError):
    """Raised when an append-only row is about to be rewritten."""


class _AppendOnlyModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise AppendOnlyError(f"{type(self).__name__} rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise AppendOnlyError(f"{type(self).__name__} rows are append-only")


class RoleAssignmentEvent(_AppendOnlyModel):
    """One grant or revoke of a fixed role, with actor, time and reason."""

    class Action(models.TextChoices):
        GRANTED = "granted", "اعطا"
        REVOKED = "revoked", "سلب"

    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="role_assignment_events",
    )
    target_username = models.CharField(max_length=150)
    role = models.CharField(max_length=32, choices=ROLE_CHOICES)
    action = models.CharField(max_length=10, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    actor_username = models.CharField(max_length=150, blank=True, default="")
    reason = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("role", "created_at"))]

    def __str__(self) -> str:
        return f"{self.action} {self.role} -> {self.target_username}"


class AuthEvent(_AppendOnlyModel):
    """One sign-in, failed sign-in or sign-out, without any password or token (011 FR-008)."""

    class Action(models.TextChoices):
        LOGIN_SUCCEEDED = "login_succeeded", "ورود موفق"
        LOGIN_FAILED = "login_failed", "ورود ناموفق"
        LOGOUT = "logout", "خروج"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="auth_events",
    )
    # Snapshot of the attempted or signed-in name; a deleted account keeps its trace.
    username = models.CharField(max_length=150, blank=True, default="")
    action = models.CharField(max_length=20, choices=Action.choices)
    # Only the client address; no session key, no CSRF token and no password is stored.
    ip_address = models.CharField(max_length=45, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("action", "created_at"))]

    def __str__(self) -> str:
        return f"{self.action} {self.username}".strip()


class SecurityEvent(_AppendOnlyModel):
    """A rejected or overridden access attempt; never stores a secret or a password."""

    class Action(models.TextChoices):
        PERMISSION_DENIED = "permission_denied", "رد دسترسی"
        SECOND_EYE_REJECTED = "second_eye_rejected", "رد تأیید خودکار"
        SECOND_EYE_OVERRIDE = "second_eye_override", "نقض اصل چشم دوم"
        SELF_ROLE_CHANGE_REJECTED = "self_role_change_rejected", "رد تغییر نقش خود"
        LAST_ADMIN_GUARD = "last_admin_guard", "گارد آخرین مدیر"
        ROLE_CHANGE_REJECTED = "role_change_rejected", "رد تغییر نقش"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    actor_username = models.CharField(max_length=150, blank=True, default="")
    action = models.CharField(max_length=40, choices=Action.choices)
    # Method and path only; no payload, no identifier of a person or a file.
    resource = models.CharField(max_length=200, blank=True, default="")
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("action", "created_at"))]

    def __str__(self) -> str:
        return f"{self.action} {self.resource}".strip()
