"""Logging filter that scrubs sensitive values (national id, password, token)."""
from __future__ import annotations

import logging
import re

_NATIONAL_ID = re.compile(r"\b\d{10}\b")
# Common token-ish hex/base64 strings of reasonable length.
_TOKEN = re.compile(r"\b[A-Za-z0-9_\-]{24,}\b")
_PASSWORD_KEY = re.compile(
    r"(?i)(password|passwd|pwd|token|secret|api[_-]?key)\s*[:=]\s*\S+"
)


class SensitiveDataFilter(logging.Filter):
    """Replace sensitive substrings in a log record before it is written."""

    REPLACEMENT = "[REDACTED]"

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover - defensive
            return True
        scrubbed = self._scrub(message)
        if scrubbed != message:
            record.msg = scrubbed
            record.args = ()
        # Also scrub any extra dict attached to the record.
        for attr in ("details", "payload", "extra"):
            value = getattr(record, attr, None)
            if isinstance(value, dict):
                setattr(record, attr, self._scrub_dict(value))
        return True

    @classmethod
    def _scrub(cls, text: str) -> str:
        text = re.sub(
            r"(?i)(password|passwd|pwd|token|secret|api[_-]?key)(\s*[:=]\s*)\S+",
            r"\1\2" + cls.REPLACEMENT,
            text,
        )
        text = _NATIONAL_ID.sub(cls.REPLACEMENT, text)
        text = _TOKEN.sub(cls.REPLACEMENT, text)
        return text

    @classmethod
    def _scrub_dict(cls, value: dict) -> dict:
        cleaned = {}
        for key, val in value.items():
            if isinstance(val, str):
                low = key.lower()
                if any(word in low for word in ("password", "token", "secret", "national", "phone")):
                    cleaned[key] = cls.REPLACEMENT
                else:
                    cleaned[key] = cls._scrub(val)
            elif isinstance(val, dict):
                cleaned[key] = cls._scrub_dict(val)
            else:
                cleaned[key] = val
        return cleaned

    @staticmethod
    def scrub(text: str) -> str:
        return SensitiveDataFilter._scrub(text)