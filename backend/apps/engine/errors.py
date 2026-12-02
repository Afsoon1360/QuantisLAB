"""Input/limit guards for the engine; every refusal has a stable code (005)."""
from __future__ import annotations


class EngineError(Exception):
    """A refused engine operation with a machine-readable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


__all__ = ["EngineError"]
