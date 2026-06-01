from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import BankConnection, BankTransaction, IdentityDocument, KycApplication, ScoringResult, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "is_staff", "is_active")
    search_fields = ("email",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"fields": ("email", "password1", "password2")}),)


admin.site.register(KycApplication)
admin.site.register(IdentityDocument)
admin.site.register(BankConnection)
admin.site.register(BankTransaction)
admin.site.register(ScoringResult)

