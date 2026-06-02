from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from core.views import AuditedTokenObtainPairView, RegisterView


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/register", RegisterView.as_view(), name="register"),
    path("api/auth/login", AuditedTokenObtainPairView.as_view(), name="login"),
    path("api/auth/refresh", TokenRefreshView.as_view(), name="refresh"),
    path("api/", include("core.urls")),
]
