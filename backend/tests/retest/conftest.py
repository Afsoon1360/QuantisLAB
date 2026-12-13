"""Role fixtures for the retest tests (roles come from apps.accounts)."""
from __future__ import annotations

import pytest

from apps.accounts.roles import ROLE_OPERATOR, ROLE_TECHNICAL_MANAGER

from ..accounts.helpers import make_user


@pytest.fixture
def tm_user(db):
    return make_user("retest_tm", role=ROLE_TECHNICAL_MANAGER)


@pytest.fixture
def operator_user(db):
    return make_user("retest_operator", role=ROLE_OPERATOR)
