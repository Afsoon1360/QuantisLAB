from django.urls import path

from .limits import (
    MethodLimitsView,
    MethodNumberPolicyView,
    MethodQualifierPolicyView,
)
from .views import (
    CorrectionActionView,
    CorrectionListView,
    MethodActionView,
    MethodDetailView,
    MethodListView,
    QcRuleActionView,
    QcRuleListView,
    ReferenceMaterialListView,
    ReferenceValueCreateView,
    RuleEventListView,
    RulePreviewView,
)

urlpatterns = [
    path("methods", MethodListView.as_view(), name="rules-method-list"),
    path("methods/<int:pk>", MethodDetailView.as_view(), name="rules-method-detail"),
    # 015: fixed sub-resources come before the generic action route, otherwise
    # "limits" would be read as a method action.
    path("methods/<int:pk>/limits", MethodLimitsView.as_view(), name="rules-method-limits"),
    path(
        "methods/<int:pk>/number-policy",
        MethodNumberPolicyView.as_view(),
        name="rules-method-number-policy",
    ),
    path(
        "methods/<int:pk>/qualifier-policy",
        MethodQualifierPolicyView.as_view(),
        name="rules-method-qualifier-policy",
    ),
    path("methods/<int:pk>/<str:action>", MethodActionView.as_view(), name="rules-method-action"),
    path("qc", QcRuleListView.as_view(), name="rules-qc-list"),
    path("qc/<int:pk>/<str:action>", QcRuleActionView.as_view(), name="rules-qc-action"),
    path("corrections", CorrectionListView.as_view(), name="rules-correction-list"),
    path(
        "corrections/<int:pk>/<str:action>",
        CorrectionActionView.as_view(),
        name="rules-correction-action",
    ),
    path(
        "reference-materials",
        ReferenceMaterialListView.as_view(),
        name="rules-reference-material-list",
    ),
    path(
        "reference-materials/<int:pk>/values",
        ReferenceValueCreateView.as_view(),
        name="rules-reference-value-create",
    ),
    path("preview", RulePreviewView.as_view(), name="rules-preview"),
    path("events", RuleEventListView.as_view(), name="rules-event-list"),
]
