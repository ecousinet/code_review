from django.urls import path

from .views import (
    AvatarFileView,
    AvatarUploadView,
    BankConnectView,
    BankTransactionListView,
    DocumentDetailView,
    DocumentFileView,
    DocumentListCreateView,
    DocumentReplaceView,
    KycApplicationView,
    MeView,
    ScoringResultView,
)


urlpatterns = [
    path("me", MeView.as_view(), name="me"),
    path("users/me/avatar", AvatarUploadView.as_view(), name="avatar-upload"),
    path("users/me/avatar/file", AvatarFileView.as_view(), name="avatar-file"),
    path("kyc/documents", DocumentListCreateView.as_view(), name="document-list"),
    path("kyc/documents/<int:pk>", DocumentDetailView.as_view(), name="document-detail"),
    path("kyc/documents/<int:pk>/replace", DocumentReplaceView.as_view(), name="document-replace"),
    path("kyc/documents/<int:pk>/file", DocumentFileView.as_view(), name="document-file"),
    path("kyc/application", KycApplicationView.as_view(), name="kyc-application"),
    path("banking/connect", BankConnectView.as_view(), name="bank-connect"),
    path("banking/transactions", BankTransactionListView.as_view(), name="bank-transactions"),
    path("banking/score", ScoringResultView.as_view(), name="bank-score"),
]
