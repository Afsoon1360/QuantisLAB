"""Lab configuration API; roles come from app 009 and are never redefined here."""
from __future__ import annotations

from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseImports, IsAdmin
from apps.imports.models import UploadedFile
from apps.rules.models import MethodVersion

from ..models import (
    Element,
    Instrument,
    InstrumentRun,
    LabConfigError,
    MethodElement,
    TestType,
    Unit,
)
from ..services import (
    add_method_element,
    assign_method,
    attach_file,
    create_instrument,
    create_run,
    set_importer_tested,
)

LIST_LIMIT = 200


def instrument_payload(row: Instrument) -> dict:
    return {
        "id": row.pk,
        "name": row.name,
        "model": row.model,
        "is_active": row.is_active,
        "has_tested_importer": row.has_tested_importer,
        "ready_for_import": row.ready_for_import,
    }


def run_payload(row: InstrumentRun) -> dict:
    return {
        "id": row.pk,
        "instrument": row.instrument_id,
        "test_type": row.test_type_id,
        "method_version": row.method_version_id,
        "method_number": (
            row.method_version.version_number if row.method_version else None
        ),
        "run_at": row.run_at.isoformat(),
        "status": row.status,
        "files": row.files.count(),
    }


class InstrumentList(APIView):
    permission_classes = (CanUseImports,)

    def get(self, request):
        rows = Instrument.objects.order_by("name", "model")[:LIST_LIMIT]
        return Response({"count": len(rows), "instruments": [instrument_payload(r) for r in rows]})

    def post(self, request):
        if not IsAdmin().has_permission(request, self):
            return Response(
                {"code": "forbidden", "detail": "ساخت دستگاه فقط برای مدیر سامانه است."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            instrument = create_instrument(
                name=str(request.data.get("name", "")),
                model=str(request.data.get("model", "")),
                actor=request.user,
                has_tested_importer=bool(request.data.get("has_tested_importer", False)),
            )
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(instrument_payload(instrument), status=status.HTTP_201_CREATED)


class ImporterTested(APIView):
    permission_classes = (IsAdmin,)

    def post(self, request, pk: int):
        instrument = Instrument.objects.filter(pk=pk).first()
        if instrument is None:
            raise Http404
        try:
            instrument = set_importer_tested(
                instrument=instrument,
                tested=bool(request.data.get("tested", True)),
                actor=request.user,
                evidence=str(request.data.get("evidence", "")),
            )
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(instrument_payload(instrument))


class TestTypeList(APIView):
    permission_classes = (IsAdmin,)

    def get(self, request):
        rows = TestType.objects.order_by("code")[:LIST_LIMIT]
        return Response(
            {
                "count": len(rows),
                "test_types": [
                    {"id": row.pk, "code": row.code, "name": row.name, "is_active": row.is_active}
                    for row in rows
                ],
            }
        )

    def post(self, request):
        code = str(request.data.get("code", "")).strip()
        name = str(request.data.get("name", "")).strip()
        if not code or not name:
            return Response(
                {"code": "invalid_test_type", "detail": "کد و نام نوع آزمون اجباری است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        row, created = TestType.objects.get_or_create(code=code, defaults={"name": name})
        return Response(
            {"id": row.pk, "code": row.code, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class RunList(APIView):
    permission_classes = (CanUseImports,)

    def get(self, request):
        queryset = InstrumentRun.objects.select_related("method_version").order_by("-run_at")
        instrument = request.query_params.get("instrument")
        if instrument and instrument.isdigit():
            queryset = queryset.filter(instrument_id=int(instrument))
        rows = list(queryset[:LIST_LIMIT])
        return Response({"count": len(rows), "runs": [run_payload(row) for row in rows]})

    def post(self, request):
        instrument = Instrument.objects.filter(pk=request.data.get("instrument")).first()
        test_type = TestType.objects.filter(pk=request.data.get("test_type")).first()
        if instrument is None or test_type is None:
            raise Http404
        method = None
        if request.data.get("method_version"):
            method = MethodVersion.objects.filter(pk=request.data["method_version"]).first()
            if method is None:
                raise Http404
        run_at = request.data.get("run_at")
        from django.utils.dateparse import parse_datetime

        parsed = parse_datetime(run_at) if isinstance(run_at, str) else None
        if parsed is None:
            return Response(
                {"code": "invalid_run_at", "detail": "زمان نوبت با قالب ISO اجباری است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            run = create_run(
                instrument=instrument,
                test_type=test_type,
                run_at=parsed,
                actor=request.user,
                method_version=method,
            )
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(run_payload(run), status=status.HTTP_201_CREATED)


class RunFiles(APIView):
    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        run = InstrumentRun.objects.filter(pk=pk).first()
        if run is None:
            raise Http404
        files = run.files.order_by("-uploaded_at")
        return Response(
            {
                "run": run.pk,
                "files": [
                    {
                        "id": item.pk,
                        "name": item.original_filename,
                        "sha256": item.sha256,
                        "parse_status": item.parse_status,
                        "uploaded_at": item.uploaded_at.isoformat(),
                    }
                    for item in files
                ],
            }
        )

    def post(self, request, pk: int):
        run = InstrumentRun.objects.filter(pk=pk).first()
        if run is None:
            raise Http404
        source = UploadedFile.objects.filter(pk=request.data.get("file")).first()
        if source is None:
            raise Http404
        try:
            attach_file(run=run, source_file=source, actor=request.user)
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"run": run.pk, "file": source.pk})


class MethodElements(APIView):
    permission_classes = (CanApproveVersion,)

    def get(self, request, pk: int):
        method = MethodVersion.objects.filter(pk=pk).first()
        if method is None:
            raise Http404
        rows = MethodElement.objects.filter(method_version=method).select_related(
            "element", "unit"
        )
        return Response(
            {
                "method_version": method.pk,
                "status": method.status,
                "elements": [
                    {
                        "id": row.pk,
                        "element": row.element.symbol,
                        "unit": row.unit.code,
                        "display_order": row.display_order,
                    }
                    for row in rows
                ],
            }
        )

    def post(self, request, pk: int):
        method = MethodVersion.objects.filter(pk=pk).first()
        element = Element.objects.filter(pk=request.data.get("element")).first()
        unit = Unit.objects.filter(pk=request.data.get("unit")).first()
        if method is None or element is None or unit is None:
            raise Http404
        try:
            link = add_method_element(
                method_version=method,
                element=element,
                unit=unit,
                actor=request.user,
                display_order=int(request.data.get("display_order", 0) or 0),
            )
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            {"id": link.pk, "element": element.symbol, "unit": unit.code},
            status=status.HTTP_201_CREATED,
        )


class RunAssignMethod(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request, pk: int):
        run = InstrumentRun.objects.filter(pk=pk).select_related("method_version").first()
        method = MethodVersion.objects.filter(pk=request.data.get("method_version")).first()
        if run is None or method is None:
            raise Http404
        try:
            run = assign_method(run=run, method_version=method, actor=request.user)
        except LabConfigError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(run_payload(run))
