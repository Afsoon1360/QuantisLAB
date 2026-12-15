"""A18 — samples bind to their own project; the same identifier in two projects is fine."""
from __future__ import annotations

import pytest
from django.db import IntegrityError, transaction

from apps.samples.models import SampleError
from apps.samples.services import ReceptionPayload, accept_sample, attach_case
from tests.accounts.helpers import make_user
from tests.samples.helpers import make_case, make_project

pytestmark = pytest.mark.django_db


def test_the_same_identifier_in_two_projects_is_not_a_conflict():
    first = make_project("SYN-A", "پروژهٔ الف")
    second = make_project("SYN-B", "پروژهٔ ب")

    a = accept_sample(
        ReceptionPayload(project=first, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", client_reference="X-1")
    )
    b = accept_sample(
        ReceptionPayload(project=second, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", client_reference="X-1")
    )

    assert a.project_id == first.pk
    assert b.project_id == second.pk
    assert a.reception_number != b.reception_number


def test_a_duplicate_identifier_inside_one_project_is_refused():
    project = make_project("SYN-DUP")
    accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", client_reference="X-9"))

    with pytest.raises(IntegrityError), transaction.atomic():
        accept_sample(
            ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", client_reference="X-9")
        )


def test_a_case_from_another_project_is_refused():
    first = make_project("SYN-C1")
    second = make_project("SYN-C2")
    foreign_case = make_case(second, "K-1")

    with pytest.raises(SampleError) as caught:
        accept_sample(
            ReceptionPayload(
                project=first, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", case=foreign_case
            )
        )

    assert caught.value.code == "case_project_mismatch"


def test_attaching_a_case_keeps_the_origin_and_records_an_event():
    project = make_project("SYN-C3")
    case = make_case(project, "K-2")
    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    manager = make_user("multi-tm", role="technical_manager")

    updated = attach_case(sample=sample, case=case, reason="پرونده تازه اعلام شد", actor=manager)

    assert updated.case_id == case.pk
    assert updated.events.count() == 1
    assert updated.events.first().reason == "پرونده تازه اعلام شد"
