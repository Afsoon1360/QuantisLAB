"""Synthetic fixtures for the sample-tracking tests (017). No real file or customer."""
from __future__ import annotations

from apps.labconfig.models import MethodElement
from apps.samples.models import Case, Project, Sample
from apps.samples.services import ReceptionPayload, accept_sample
from tests.labconfig.helpers import make_element, make_test_type, make_unit
from tests.fixtures.hypothetical_rules import build_method


def make_project(code: str = "SYN-P1", name: str = "پروژه آزمایشی") -> Project:
    return Project.objects.create(code=code, name=name)


def make_case(project: Project, code: str = "C1") -> Case:
    return Case.objects.create(project=project, code=code, title="پرونده آزمایشی")


def make_sample(*, project: Project | None = None, client_reference: str = "") -> Sample:
    project = project or make_project()
    return accept_sample(
        ReceptionPayload(
            project=project,
            origin="internal",
            bringer_name="SYN-BRINGER",
            bringer_phone="09120000000",
            client_reference=client_reference,
        )
    )


def make_method_with_elements(*symbols: str, method_code: str = "SYN-METHOD"):
    """A draft method whose allowed element list is exactly ``symbols``."""
    method = build_method(method_code=method_code)
    unit = make_unit()
    for symbol in symbols:
        MethodElement.objects.create(
            method_version=method, element=make_element(symbol), unit=unit
        )
    return method


__all__ = [
    "make_case",
    "make_method_with_elements",
    "make_project",
    "make_sample",
    "make_test_type",
]
