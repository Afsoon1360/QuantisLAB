"""Session authentication that answers 401 (not 403) for an absent session (011 FR-002).

DRF answers 403 when the first authenticator exposes no ``WWW-Authenticate`` header,
which is the case for the stock ``SessionAuthentication``. The SPA must be able to tell
"nobody is signed in" apart from "signed in but not allowed", so the header is provided
and the missing-session response becomes 401 with a JSON body.
"""
from __future__ import annotations

from rest_framework.authentication import SessionAuthentication


class SessionAuthentication401(SessionAuthentication):
    """Django session auth, with a 401 challenge for anonymous callers."""

    def authenticate_header(self, request) -> str:
        return "Session"
