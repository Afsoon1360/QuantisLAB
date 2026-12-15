"""Sample API: atomic reception, separated origin list and reason-bearing changes."""
from __future__ import annotations

from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseSamples

from ..models import Case, Project, Sample, SampleError
from ..services import ReceptionPayload, accept_sample, change_origin
from .serializers import OriginChangeSerializer, SampleCreateSerializer, sample_payload

LIST_LIMIT = 200


def _project(pk: int) -> Project:
    from django.http import Http404

    project = Project.objects.filter(pk=pk).first()
    if project is None:
        raise Http404
    return project


class SampleListCreate(APIView):
    permission_classes = (CanUseSamples,)

    def get(self, request):
        queryset = Sample.objects.select_related("project", "case").order_by(
            "-accepted_at", "-id"
        )
        origin = request.query_params.get("origin")
        if origin in Sample.Origin.values:
            queryset = queryset.filter(origin=origin)
        month = request.query_params.get("month")
        if month and len(month) == 7 and "-" in month:
            year, month_value = month.split("-", 1)
            if year.isdigit() and month_value.isdigit():
                queryset = queryset.filter(
                    jalali_year=int(year), jalali_month=int(month_value)
                )
        rows = list(queryset[:LIST_LIMIT])
        internal = [row for row in rows if row.origin == Sample.Origin.INTERNAL]
        external = [row for row in rows if row.origin == Sample.Origin.EXTERNAL]
        return Response(
            {
                "count": len(rows),
                "internal": [sample_payload(row, user=request.user) for row in internal],
                "external": [sample_payload(row, user=request.user) for row in external],
            }
        )

    def post(self, request):
        serializer = SampleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        project = _project(data["project"])
        case = None
        if data.get("case"):
            case = Case.objects.filter(pk=data["case"]).first()
            if case is None:
                return Response(
                    {"code": "case_not_found", "detail": "پرونده یافت نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        try:
            sample = accept_sample(
                ReceptionPayload(
                    project=project,
                    case=case,
                    origin=data["origin"],
                    actor=request.user,
                    client_reference=data.get("client_reference", ""),
                    bringer_name=data.get("bringer_name", ""),
                    bringer_org=data.get("bringer_org", ""),
                    bringer_phone=data.get("bringer_phone", ""),
                    bringer_address=data.get("bringer_address", ""),
                    bringer_landline=data.get("bringer_landline", ""),
                    bringer_national_id=data.get("bringer_national_id", ""),
                    sample_type=data.get("sample_type", ""),
                    quantity=data.get("quantity"),
                    quantity_unit=data.get("quantity_unit", ""),
                    container_count=data.get("container_count"),
                    description=data.get("description", ""),
                    sample_location=data.get("sample_location", ""),
                    priority=data.get("priority", "normal"),
                    receiver_name=data.get("receiver_name", ""),
                    accepted_at=data.get("accepted_at"),
                )
            )
        except SampleError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        except IntegrityError:
            return Response(
                {
                    "code": "duplicate_in_project",
                    "detail": "این شناسه در همین پروژه قبلاً پذیرش شده است.",
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            sample_payload(sample, user=request.user), status=status.HTTP_201_CREATED
        )


class SampleOriginChange(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request, pk: int):
        from django.http import Http404

        sample = Sample.objects.filter(pk=pk).select_related("project").first()
        if sample is None:
            raise Http404
        serializer = OriginChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            sample = change_origin(
                sample=sample,
                origin=serializer.validated_data["origin"],
                reason=serializer.validated_data["reason"],
                actor=request.user,
            )
        except SampleError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(sample_payload(sample, user=request.user))


class ProjectList(APIView):
    permission_classes = (CanUseSamples,)

    def get(self, request):
        rows = Project.objects.order_by("code")[:LIST_LIMIT]
        return Response(
            {
                "count": len(rows),
                "projects": [
                    {"id": row.pk, "code": row.code, "name": row.name} for row in rows
                ],
            }
        )


class ProjectCreate(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request):
        code = str(request.data.get("code", "")).strip()
        name = str(request.data.get("name", "")).strip()
        if not code or not name:
            return Response(
                {"code": "invalid_project", "detail": "کد و نام پروژه اجباری است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        project, created = Project.objects.get_or_create(
            code=code, defaults={"name": name}
        )
        return Response(
            {"id": project.pk, "code": project.code, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
