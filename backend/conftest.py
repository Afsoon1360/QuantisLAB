"""Pytest bootstrap: expose the backend package root for `apps.*` imports.

The structural parser is intentionally Django-free, so its tests can run with
`-p no:django` even when the runtime secrets file is unavailable to the current
account.
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
