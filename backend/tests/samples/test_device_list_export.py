"""A18 (operational part) — instrument list, warning label, template versions (018)."""
from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from apps.samples.export import device_list as service
from apps.samples.models import DeviceListExport, DeviceListTemplate, SampleError
from apps.samples.services import transition_status
from tests.accounts.helpers import auth_client, make_user
from apps.samples.services import create_test_request
from tests.labconfig.helpers import make_element
from tests.samples.helpers import make_project, make_sample, make_test_type

pytestmark = pytest.mark.django_db

URL = "/api/samples/samples/device-list/"


def _manager(name: str = "device-tm"):
    return make_user(name, role="technical_manager")


def test_the_csv_keeps_the_column_order_and_carries_the_warning():
    project = make_project()
    for _ in range(3):
        make_sample(project=project)
    operator = make_user("device-op", role="operator")

    response = auth_client(operator).get(URL)

    assert response.status_code == 200, response.content
    text = response.content.decode("utf-8-sig")
    lines = text.splitlines()
    assert lines[0] == f"# {service.WARNING_TEXT}"
    assert lines[1] == "Acceptance code,Lab. NO.,Sample type,Requested elements"
    assert len(lines) == 2 + 3
    assert response["X-Device-List-Rows"] == "3"


def test_the_xlsx_has_the_warning_row_and_a_stable_order():
    project = make_project()
    first = make_sample(project=project)
    second = make_sample(project=project)
    operator = make_user("device-op2", role="operator")

    response = auth_client(operator).get(f"{URL}?file_format=xlsx")

    assert response.status_code == 200
    sheet = load_workbook(io.BytesIO(response.content)).active
    assert sheet.cell(row=1, column=1).value == service.WARNING_TEXT
    assert [sheet.cell(row=3, column=index).value for index in range(1, 5)] == [
        "Acceptance code",
        "Lab. NO.",
        "Sample type",
        "Requested elements",
    ]
    codes = [sheet.cell(row=index, column=1).value for index in (4, 5)]
    assert codes == [first.reception_number, second.reception_number]


def test_each_acceptance_code_appears_once_with_its_requests():
    project = make_project()
    sample = make_sample(project=project, client_reference="SYN-LAB-1")
    make_test_type("ICP")
    make_element("Cu")
    make_element("Zn")
    operator = make_user("device-op3", role="operator")

    create_test_request(
        actor=operator,
        sample=sample,
        test_type=make_test_type("ICP-DEV"),
        requested_elements=["Cu", "Zn"],
    )

    response = auth_client(operator).get(URL)
    lines = response.content.decode("utf-8-sig").splitlines()

    assert len(lines) == 3
    assert lines[2].startswith(f"{sample.reception_number},SYN-LAB-1,ICP-DEV,")
    assert "Cu" in lines[2] and "Zn" in lines[2]
    codes = [line.split(",")[0] for line in lines[2:]]
    assert len(codes) == len(set(codes))


def test_a_voided_sample_is_left_out_and_counted():
    project = make_project()
    keep = make_sample(project=project)
    voided = make_sample(project=project)
    transition_status(actor=None, sample=voided, to_status="voided", reason="ظرف شکست")
    operator = make_user("device-op4", role="operator")

    response = auth_client(operator).get(URL)

    text = response.content.decode("utf-8-sig")
    assert keep.reception_number in text
    assert voided.reception_number not in text
    assert response["X-Device-List-Excluded-Voided"] == "1"
    record = DeviceListExport.objects.get()
    assert record.excluded_voided == 1
    assert record.row_count == 1


def test_include_voided_marks_the_row_instead_of_hiding_it():
    project = make_project()
    voided = make_sample(project=project)
    transition_status(actor=None, sample=voided, to_status="voided", reason="ظرف شکست")
    operator = make_user("device-op5", role="operator")

    response = auth_client(operator).get(f"{URL}?include_voided=1")

    text = response.content.decode("utf-8-sig")
    assert voided.reception_number in text
    assert response["X-Device-List-Excluded-Voided"] == "0"
    assert DeviceListExport.objects.get().excluded_voided == 0


def test_every_export_is_recorded_with_actor_time_and_hash():
    project = make_project()
    make_sample(project=project)
    operator = make_user("device-op6", role="operator")

    response = auth_client(operator).get(URL)

    record = DeviceListExport.objects.get()
    assert record.created_by_id == operator.pk
    assert record.created_at is not None
    assert record.file_sha256 == response["X-Device-List-Sha256"]
    assert len(record.file_sha256) == 64
    assert record.export_format == "csv"
    assert record.template_id is None


def test_an_operator_cannot_create_or_approve_a_template():
    operator = make_user("device-op7", role="operator")
    manager = _manager()
    created = auth_client(manager).post(
        "/api/samples/samples/device-list/templates/",
        {"columns": ["acceptance_code", "status"]},
        format="json",
    )
    assert created.status_code == 201
    template_id = created.json()["id"]

    refused_create = auth_client(operator).post(
        "/api/samples/samples/device-list/templates/",
        {"columns": ["acceptance_code"]},
        format="json",
    )
    refused_approve = auth_client(operator).post(
        f"/api/samples/samples/device-list/templates/{template_id}/approve/"
    )

    assert refused_create.status_code == 403
    assert refused_approve.status_code == 403


def test_an_approved_template_is_locked_and_a_new_version_keeps_the_old_output():
    project = make_project()
    sample = make_sample(project=project)
    manager = _manager("device-tm2")
    first = service.create_template_version(
        actor=manager, columns=["acceptance_code", "lab_no"]
    )
    service.approve_template(template=first, actor=manager)

    old = service.build_device_list(actor=manager, export_format="csv", template=first)
    assert old.content.decode("utf-8-sig").splitlines()[1] == "Acceptance code,Lab. NO."

    first.columns = ["acceptance_code"]
    with pytest.raises(SampleError):
        first.save()

    second = service.create_template_version(
        actor=manager, columns=["acceptance_code", "sample_type"]
    )
    assert second.version_number == 2
    service.approve_template(template=second, actor=manager)
    first.refresh_from_db()
    assert first.status == DeviceListTemplate.Status.RETIRED

    fresh = service.build_device_list(actor=manager, export_format="csv")
    assert fresh.content.decode("utf-8-sig").splitlines()[1] == (
        "Acceptance code,Sample type"
    )
    again = service.build_device_list(
        actor=manager, export_format="csv", template=first, record=False
    )
    assert again.content == old.content
    assert sample.reception_number in again.content.decode("utf-8-sig")


def test_an_unknown_or_repeated_column_is_refused():
    manager = _manager("device-tm3")

    with pytest.raises(service.DeviceListError) as unknown:
        service.create_template_version(actor=manager, columns=["magic_column"])
    with pytest.raises(service.DeviceListError) as repeated:
        service.create_template_version(
            actor=manager, columns=["acceptance_code", "acceptance_code"]
        )
    with pytest.raises(service.DeviceListError) as empty:
        service.create_template_version(actor=manager, columns=[])

    assert unknown.value.code == "unknown_column"
    assert repeated.value.code == "duplicate_column"
    assert empty.value.code == "empty_columns"


def test_the_label_is_svg_with_a_local_qr_and_no_external_url():
    project = make_project()
    sample = make_sample(project=project, client_reference="SYN-LABEL-1")
    operator = make_user("device-op8", role="operator")

    response = auth_client(operator).get(
        f"/api/samples/samples/{sample.pk}/label.svg"
    )

    assert response.status_code == 200
    svg = response.content.decode("utf-8")
    assert response["Content-Type"].startswith("image/svg+xml")
    assert sample.reception_number in svg
    assert 'href="data:image/svg+xml' in svg
    assert "http://" not in svg.replace("http://www.w3.org/2000/svg", "")
    assert service.WARNING_TEXT in svg


def test_the_export_requires_a_session():
    from rest_framework.test import APIClient

    assert APIClient().get(URL).status_code in {401, 403}
