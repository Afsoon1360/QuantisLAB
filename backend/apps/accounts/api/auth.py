"""Session sign-in, sign-out and CSRF bootstrap for the SPA (011 FR-001 … FR-008).

Design notes
------------
* The session is Django's own cookie session: ``HttpOnly`` and ``SameSite=Lax`` are fixed
  in settings, and ``Secure`` is on outside ``DEBUG``. No token ever reaches
  ``localStorage`` or the URL.
* DRF views are CSRF-exempt by default, so ``login`` and ``logout`` enforce the CSRF
  check explicitly through ``SessionAuthentication.enforce_csrf``. A request without
  the double-submit token is refused with 403 and changes nothing.
* ``GET /api/auth/csrf/`` sets the cookie and returns the masked token in the body,
  because ``CSRF_COOKIE_HTTPONLY`` keeps JavaScript from reading the cookie. The token
  lives in module memory in the SPA.
* A failed sign-in answers with one neutral message; an inactive account is named only
  when the account actually exists, and every attempt is appended to ``AuthEvent``
  without a password or a token.
"""
from __future__ import annotations

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AuthEvent
from .views import user_payload

INVALID_CREDENTIALS = {
    "code": "invalid_credentials",
    "detail": "نام کاربری یا گذرواژه درست نیست.",
}
INACTIVE_ACCOUNT = {
    "code": "inactive_account",
    "detail": "این حساب کاربری غیرفعال است.",
}
MISSING_FIELDS = {
    "code": "missing_fields",
    "detail": "نام کاربری و گذرواژه را وارد کنید.",
}

#: Enforced on every state-changing auth call; DRF views are otherwise CSRF-exempt.
CSRF_GUARD = SessionAuthentication()


def _client_ip(request) -> str:
    """The direct peer address only; ``X-Forwarded-For`` is not trusted here."""
    return (request.META.get("REMOTE_ADDR") or "")[:45]


def _reject_without_csrf(request) -> None:
    """Raise DRF's PermissionDenied (403) when the CSRF token is missing or wrong."""
    CSRF_GUARD.enforce_csrf(request)


class CsrfView(APIView):
    """GET /api/auth/csrf/ — set the cookie and hand the masked token to the SPA."""

    authentication_classes = ()
    permission_classes = (AllowAny,)

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginView(APIView):
    """POST /api/auth/login/ — establish a session cookie for a valid account."""

    authentication_classes = ()
    permission_classes = (AllowAny,)

    def post(self, request):
        _reject_without_csrf(request)

        username = str(request.data.get("username", "")).strip()
        password = str(request.data.get("password", ""))
        if not username or not password:
            return Response(MISSING_FIELDS, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(request, username=username, password=password)
        if user is None:
            known = get_user_model().objects.filter(username=username).first()
            inactive = known is not None and not known.is_active
            AuthEvent.objects.create(
                user=known if inactive else None,
                username=username[:150],
                action=AuthEvent.Action.LOGIN_FAILED,
                ip_address=_client_ip(request),
            )
            payload = INACTIVE_ACCOUNT if inactive else INVALID_CREDENTIALS
            return Response(
                payload,
                status=(
                    status.HTTP_403_FORBIDDEN
                    if inactive
                    else status.HTTP_400_BAD_REQUEST
                ),
            )

        # A session is only opened after the identity is proven; the key rotates here,
        # so the CSRF token returned below is the one valid for the new session.
        django_login(request, user)
        AuthEvent.objects.create(
            user=user,
            username=user.username,
            action=AuthEvent.Action.LOGIN_SUCCEEDED,
            ip_address=_client_ip(request),
        )
        return Response(
            {"user": user_payload(user), "csrfToken": get_token(request)},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """POST /api/auth/logout/ — end the session completely and record the sign-out."""

    # The default session authenticator stays enabled, so a missing session answers 401
    # through the configured authentication header instead of a bare 403.
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        _reject_without_csrf(request)
        user = request.user
        AuthEvent.objects.create(
            user=user,
            username=user.username,
            action=AuthEvent.Action.LOGOUT,
            ip_address=_client_ip(request),
        )
        django_logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
