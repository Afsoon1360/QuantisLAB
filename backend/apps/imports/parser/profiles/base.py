"""A named instrument file format: detection, parsing and an independent version.

A profile is a plugin around the existing parser; the first profile wraps the
ICP-OES parser unchanged so every earlier record stays reproducible. A new
instrument format is a new profile added only after a real anonymised sample file
arrives (023 FR-002, FR-006).
"""
from __future__ import annotations


class ParserProfileError(ValueError):
    """A refused or missing parser profile with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class ParserProfile:
    """One instrument format; subclasses set the three identity fields."""

    #: Stable machine name stored on every uploaded file.
    name: str = ""
    #: Persian label for the API and the UI.
    label: str = ""
    #: Independent version of this format's parser (023 FR-005).
    version: str = ""
    #: True only after the profile was tested on a real anonymised file.
    tested: bool = False

    def detect(self, workbook) -> bool:  # pragma: no cover - interface only
        raise NotImplementedError

    def parse(self, workbook):  # pragma: no cover - interface only
        raise NotImplementedError

    def describe(self) -> dict:
        return {
            "name": self.name,
            "label": self.label,
            "version": self.version,
            "tested": self.tested,
        }


__all__ = ["ParserProfile", "ParserProfileError"]
