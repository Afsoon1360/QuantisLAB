"""Physical deletion is forbidden; deactivation keeps history (010 T010)."""
from __future__ import annotations

import pytest

from apps.labconfig.models import LabConfigError
from apps.labconfig.services import deactivate_instrument
from tests.accounts.helpers import make_user
from tests.labconfig.helpers import make_element, make_instrument

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("factory", [make_instrument, make_element])
def test_models_refuse_physical_delete(factory):
    row = factory()

    with pytest.raises(LabConfigError) as caught:
        row.delete()

    assert caught.value.code == "delete_forbidden"


def test_deactivation_keeps_the_row_and_records_an_event():
    admin = make_user("no-delete-admin", role="admin")
    instrument = make_instrument(name="دستگاه حذف‌نشدنی", model="KEEP-1")

    deactivate_instrument(instrument=instrument, actor=admin, reason="خروج از سرویس")

    instrument.refresh_from_db()
    assert instrument.is_active is False
    from apps.labconfig.models import SettingsChangeEvent

    event = SettingsChangeEvent.objects.get(entity="instrument", entity_id=instrument.pk)
    assert event.action == "deactivated"
    assert event.detail["reason"] == "خروج از سرویس"
