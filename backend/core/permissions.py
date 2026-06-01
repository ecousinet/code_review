from rest_framework.permissions import BasePermission


def owned_queryset(queryset, user, owner_field="user"):
    """Return only rows owned by user through a declared ORM relationship."""
    return queryset.filter(**{owner_field: user})


class IsOwner(BasePermission):
    """Reusable object-level backstop for models with a direct user owner."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id

