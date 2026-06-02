from django.urls import path

from .views import (
    AuditEventListView,
    BankConnectView,
    BankTransactionListView,
    DocumentDetailView,
    DocumentFileView,
    DocumentListCreateView,
    KycApplicationView,
    MeView,
    ScoringResultView,
)


urlpatterns = [
    path("me", MeView.as_view(), name="me"),
    path("kyc/documents", DocumentListCreateView.as_view(), name="document-list"),
    path("kyc/documents/<int:pk>", DocumentDetailView.as_view(), name="document-detail"),
    path("kyc/documents/<int:pk>/file", DocumentFileView.as_view(), name="document-file"),
    path("kyc/application", KycApplicationView.as_view(), name="kyc-application"),
    path("audit/events", AuditEventListView.as_view(), name="audit-events"),
    path("banking/connect", BankConnectView.as_view(), name="bank-connect"),
    path("banking/transactions", BankTransactionListView.as_view(), name="bank-transactions"),
    path("banking/score", ScoringResultView.as_view(), name="bank-score"),
]
