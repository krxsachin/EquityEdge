from rest_framework.permissions import BasePermission


class AllowedRolesPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        allowed_roles = getattr(view, "allowed_roles", None)
        if allowed_roles is None:
            role_map = getattr(view, "role_map", {})
            allowed_roles = role_map.get(getattr(view, "action", None))

        if allowed_roles is None:
            return True

        return user.role in allowed_roles
