"""Fixtures for the three fixed roles (009)."""
from __future__ import annotations

import pytest

from apps.accounts.roles import ROLE_ADMIN, ROLE_OPERATOR, ROLE_TECHNICAL_MANAGER

from .helpers import make_user


@pytest.fixture
def roleless_user(db):
    return make_user("roleless", role=None)


@pytest.fixture
def operator_user(db):
    return make_user("operator1", role=ROLE_OPERATOR)


@pytest.fixture
def technical_manager_user(db):
    return make_user("techmanager1", role=ROLE_TECHNICAL_MANAGER)


@pytest.fixture
def admin_user(db):
    return make_user("admin1", role=ROLE_ADMIN)
