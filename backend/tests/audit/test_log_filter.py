"""020 US3 — the log filter hides national ids, passwords and tokens."""
from __future__ import annotations

import logging

from apps.audit.filters import SensitiveDataFilter


def _record(message: str, **extra) -> logging.LogRecord:
    record = logging.LogRecord(
        name="quantislab.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_national_id_is_replaced():
    record = _record("پذیرش نمونه 0012345678 ثبت شد")
    SensitiveDataFilter().filter(record)

    assert "0012345678" not in record.getMessage()
    assert SensitiveDataFilter.REPLACEMENT in record.getMessage()


def test_password_and_token_are_replaced():
    record = _record("login password=SYN-Secret-1 token: SYN-abcdefghijklmnopqrstuvwxyz")
    SensitiveDataFilter().filter(record)
    text = record.getMessage()

    assert "SYN-Secret-1" not in text
    assert "SYN-abcdefghijklmnopqrstuvwxyz" not in text


def test_long_token_string_is_replaced():
    record = _record("key SYN0123456789abcdefghijklmnop used")
    SensitiveDataFilter().filter(record)

    assert "SYN0123456789abcdefghijklmnop" not in record.getMessage()


def test_extra_dict_is_scrubbed_and_kept():
    record = _record("event", details={"password": "SYN-x", "phone": "09120000000"})
    SensitiveDataFilter().filter(record)

    assert record.details["password"] == SensitiveDataFilter.REPLACEMENT
    assert record.details["phone"] == SensitiveDataFilter.REPLACEMENT


def test_plain_message_passes_through():
    record = _record("یافته‌های QC ذخیره شد")

    assert SensitiveDataFilter().filter(record) is True
    assert record.getMessage() == "یافته‌های QC ذخیره شد"
