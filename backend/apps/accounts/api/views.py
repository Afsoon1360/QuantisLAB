"""Accounts API: who am I, who exists, and who may change a role (009 US3, US4).

Nothing here authenticates a user: Django auth does that. These endpoints only expose
roles/capabilities and the audited role-change operation.
"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..permissions import IsAdmin
from ..roles import ROLE_LABELS, capabilities_for_user, is_admin, roles_for_user
from ..services import AccountsError, set_role

MAX_USERS = 200
NOT_FOUND = {"code": "user_not_found", "detail": "کاربر یافت نشد."}


def _user_payload(user) -> dict:
    roles = roles_for_user(user)
    return {
        "id": user.pk,
        "username": user.username,
        "is_active": user.is_active,
        "roles": roles,
        "role_labels": [ROLE_LABELS[role] for role in roles],
        "capabilities": sorted(capabilities_for_user(user)),
        "is_admin": is_admin(user),
    }


class MeView(APIView):
    """GET /api/accounts/me — the caller's own roles and capabilities."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        payload = _user_payload(request.user)
        payload["last_login"] = request.user.last_login
        return Response(payload)


class UserListView(APIView):
    """GET /api/accounts/users — admin only (009 US4)."""

    permission_classes = (IsAdmin,)

    def get(self, request):
        users = (
            get_user_model()
            .objects.order_by("username")
            .prefetch_related("groups")[:MAX_USERS]
        )
        return Response({"count": len(users), "users": [_user_payload_by_instance(u) for u in users]})


def _user_payload_by_instance(user) -> dict:
    payload = _user_payload(user)
    payload["last_login"] = user.last_login
    payload["date_joined"] = user.date_joined
    return payload


class UserRoleView(APIView):
    """POST /api/accounts/users/{id}/roles — grant or revoke one fixed role."""

    permission_classes = (IsAdmin,)

    def post(self, request, pk: int):
        user = get_user_model().objects.filter(pk=pk).first()
        if user is None:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)

        role = str(request.data.get("role", "")).strip()
        action = str(request.data.get("action", "grant")).strip().lower()
        reason = str(request.data.get("reason", "")).strip()

        if action not in {"grant", "revoke"}:
            return Response(
                {
                    "code": "invalid_action",
                    "detail": "اقدام باید grant یا revoke باشد.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            event = set_role(
                user, role, request.user, grant=action == "grant", reason=reason
            )
        except AccountsError as exc:
            code = (
                status.HTTP_403_FORBIDDEN
                if exc.code == "not_admin"
                else status.HTTP_400_BAD_REQUEST
            )
            return Response({"code": exc.code, "detail": exc.message}, status=code)

        return Response(
            {
                "user": _user_payload(user),
                "event": (
                    {
                        "id": event.id,
                        "action": event.action,
                        "role": event.role,
                        "reason": event.reason,
                        "created_at": event.created_at,
                        "actor_username": event.actor_username,
                    }
                    if event
                    else None
                ),
                "changed": event is not None,
            },
            status=status.HTTP_200_OK,
        )
