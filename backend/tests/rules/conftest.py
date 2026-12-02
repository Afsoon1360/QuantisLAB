"""Role fixtures for the rules tests (roles come from apps.accounts)."""
from __future__ import annotations

import pytest

from apps.accounts.roles import ROLE_ADMIN, ROLE_OPERATOR, ROLE_TECHNICAL_MANAGER

from ..accounts.helpers import make_user


@pytest.fixture
def tm_user(db):
    return make_user("tm1", role=ROLE_TECHNICAL_MANAGER)


@pytest.fixture
def tm2_user(db):
    return make_user("tm2", role=ROLE_TECHNICAL_MANAGER)


@pytest.fixture
def rule_admin(db):
    return make_user("ruleadmin", role=ROLE_ADMIN)


@pytest.fixture
def operator_user(db):
    return make_user("ruleoperator", role=ROLE_OPERATOR)


@pytest.fixture
def roleless_user(db):
    return make_user("ruleroleless", role=None)
