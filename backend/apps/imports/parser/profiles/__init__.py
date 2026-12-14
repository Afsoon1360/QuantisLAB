"""Registry of instrument file profiles.

Only formats with a tested parser belong here. A second instrument becomes a new
module and a new entry; nothing is guessed from a file name or a sheet title.
"""
from __future__ import annotations

from .base import ParserProfile, ParserProfileError
from .icp_oes import IcpOesProfile

DEFAULT_PROFILE = IcpOesProfile.name

PROFILES: dict[str, ParserProfile] = {
    IcpOesProfile.name: IcpOesProfile(),
}


def get_profile(name: str | None) -> ParserProfile:
    """Return the profile by name, or refuse with a clear reason."""
    key = (name or DEFAULT_PROFILE).strip() or DEFAULT_PROFILE
    profile = PROFILES.get(key)
    if profile is None:
        raise ParserProfileError(
            "profile_not_tested",
            "برای این قالب فایل واردکنندهٔ آزموده‌ای وجود ندارد؛ "
            "تا دریافت نمونهٔ واقعی و تأیید ساختار، آپلود مسدود است.",
        )
    return profile


def available_profiles() -> list[dict]:
    return [profile.describe() for profile in PROFILES.values()]


__all__ = [
    "DEFAULT_PROFILE",
    "PROFILES",
    "ParserProfile",
    "ParserProfileError",
    "available_profiles",
    "get_profile",
]
