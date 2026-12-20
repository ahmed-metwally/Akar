"""Default DRF permission: deny unless a view opts in.

A view that forgets to declare its permission class is the common way an
internal endpoint becomes public. Denying by default makes that mistake fail
loudly in a test instead of silently in production.
"""
from rest_framework.permissions import BasePermission


class DenyByDefault(BasePermission):
    """Refuse every request. Views override `permission_classes` explicitly."""

    def has_permission(self, request, view) -> bool:
        return False
