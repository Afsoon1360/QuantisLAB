"""023 — the parser profile registry dispatches without changing the first parser."""
from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from apps.imports.parser.constants import PARSER_VERSION
from apps.imports.parser.profiles import (
    DEFAULT_PROFILE,
    PROFILES,
    ParserProfileError,
    available_profiles,
    get_profile,
)
from apps.imports.parser.profiles.icp_oes import IcpOesProfile
from apps.imports.parser.readings import parse_workbook
from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db


def _workbook():
    return load_workbook(io.BytesIO(synthetic_xlsx_bytes()), read_only=True, data_only=True)


def test_default_profile_is_the_tested_icp_oes_format():
    profile = get_profile(None)

    assert profile.name == DEFAULT_PROFILE
    assert isinstance(profile, IcpOesProfile)
    assert profile.tested is True
    assert profile.version == PARSER_VERSION
    assert available_profiles()[0]["name"] == "icp_oes"


def test_profile_parse_is_the_existing_parser():
    workbook = _workbook()
    try:
        result = get_profile("icp_oes").parse(workbook)
    finally:
        workbook.close()
    workbook = _workbook()
    try:
        direct = parse_workbook(workbook)
    finally:
        workbook.close()

    assert result.parser_version == direct.parser_version
    assert len(result.readings) == len(direct.readings)
    assert [reading.sheet for reading in result.readings] == [
        reading.sheet for reading in direct.readings
    ]


def test_detect_accepts_a_known_workbook_and_refuses_an_empty_one():
    from openpyxl import Workbook

    known = _workbook()
    empty = Workbook()
    try:
        assert get_profile("icp_oes").detect(known) is True
        assert get_profile("icp_oes").detect(empty) is False
    finally:
        known.close()


def test_unknown_profile_is_refused_with_a_clear_code():
    with pytest.raises(ParserProfileError) as excinfo:
        get_profile("second_instrument")

    assert excinfo.value.code == "profile_not_tested"
    assert "second_instrument" not in PROFILES
