"""The first profile: the tested ICP-OES workbook of the first instrument (001).

It calls the existing parser directly, so the refactor adds a dispatch layer
without changing one byte of the parsing rules.
"""
from __future__ import annotations

from ..constants import PARSER_VERSION
from ..readings import parse_workbook
from ..sheets import inspect_workbook
from .base import ParserProfile


class IcpOesProfile(ParserProfile):
    name = "icp_oes"
    label = "ICP-OES (قالب نخست)"
    version = PARSER_VERSION
    tested = True

    def detect(self, workbook) -> bool:
        """A workbook of this format has at least one of the nine known sheets.

        Only the expected names count: an unrelated extra sheet must not make an
        arbitrary workbook look like an ICP-OES export.
        """
        return any(
            report.present and report.expected for report in inspect_workbook(workbook)
        )

    def parse(self, workbook):
        return parse_workbook(workbook)


__all__ = ["IcpOesProfile"]
