"""Synthetic project/case fixtures for the reception tests (no real customer data)."""
from __future__ import annotations

from apps.samples.models import Case, Project


def make_project(code: str = "SYN-P1", name: str = "پروژه آزمایشی") -> Project:
    return Project.objects.create(code=code, name=name)


def make_case(project: Project, code: str = "C1") -> Case:
    return Case.objects.create(project=project, code=code, title="پرونده آزمایشی")
