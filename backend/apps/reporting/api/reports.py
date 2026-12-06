"""Report collection mounted at ``/api/reports/`` (014).

The list and the create action share one URL because they are one collection; the
permission is chosen by method so listing stays a read while issuing stays with the
scientific role. The 006 logic is reused, never copied.
"""
from __future__ import annotations

from apps.accounts.permissions import CanApproveVersion, CanUseImports

from .views import ReportCreate, ReportList


class ReportCollectionView(ReportList):
    """``GET`` lists issued reports; ``POST`` issues a new immutable version."""

    def get_permissions(self):
        if self.request.method == "POST":
            return [CanApproveVersion()]
        return [CanUseImports()]

    def post(self, request):
        return ReportCreate.post(self, request)
