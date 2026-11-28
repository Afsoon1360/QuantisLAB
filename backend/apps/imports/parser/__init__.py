"""Structural ICP-OES XLSX parser.

This package is deliberately free of Django imports: it only depends on openpyxl and
the standard library, so it can be tested without database credentials or runtime
secrets. It performs *no* QC evaluation, no correction and no unit conversion.
"""
