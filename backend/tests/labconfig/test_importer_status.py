"""A new instrument is not import-ready until its importer has been tested (010 US1)."""
from __future__ import annotations

import pytest

from apps.labconfig.models import LabConfigError
from apps.labconfig.services import create_instrument, set_importer_tested
from tests.accounts.helpers import make_user

pytestmark = pytest.mark.django_db


def test_a_new_instrument_is_active_but_not_import_ready():
    admin = make_user("lab-admin", role="admin")

    instrument = create_instrument(name="دستگاه نو", model="N-1", actor=admin)

    assert instrument.is_active is True
    assert instrument.has_tested_importer is False
    assert instrument.ready_for_import is False


def test_marking_an_importer_tested_needs_evidence():
    admin = make_user("lab-admin2", role="admin")
    instrument = create_instrument(name="دستگاه ۲", model="N-2", actor=admin)

    with pytest.raises(LabConfigError) as caught:
        set_importer_tested(instrument=instrument, tested=True, actor=admin)

    assert caught.value.code == "evidence_required"
    instrument.refresh_from_db()
    assert instrument.has_tested_importer is False


def test_evidence_turns_the_device_import_ready_and_is_recorded():
    admin = make_user("lab-admin3", role="admin")
    instrument = create_instrument(name="دستگاه ۳", model="N-3", actor=admin)

    set_importer_tested(
        instrument=instrument, tested=True, actor=admin, evidence="آزمون روی فایل نمونهٔ ۱۴۰۵/۰۹"
    )

    instrument.refresh_from_db()
    assert instrument.ready_for_import is True
    from apps.labconfig.models import SettingsChangeEvent

    assert SettingsChangeEvent.objects.filter(
        entity="instrument", entity_id=instrument.pk
    ).count() == 2


def test_duplicate_name_and_model_is_refused():
    admin = make_user("lab-admin4", role="admin")
    create_instrument(name="دستگاه ۴", model="N-4", actor=admin)

    with pytest.raises(LabConfigError) as caught:
        create_instrument(name="دستگاه ۴", model="N-4", actor=admin)

    assert caught.value.code == "duplicate_instrument"

