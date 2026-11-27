from rest_framework.permissions import BasePermission

from .models import RolePermission


def is_super_admin(user):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return user.user_roles.filter(role__code='super_admin', role__is_active=True).exists()


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_super_admin(request.user)


class HasModulePermission(BasePermission):
    """
    Reusable DRF permission class.
    Views must define `module_code = '<module_code>'`.
    Optional: `action_permission_map = {'custom_action': 'export'}` on ViewSets.
    """

    METHOD_PERMISSION_MAP = {
        'GET': 'view',
        'HEAD': 'view',
        'OPTIONS': 'view',
        'POST': 'create',
        'PUT': 'edit',
        'PATCH': 'edit',
        'DELETE': 'delete',
    }

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False

        # Super Admin has complete system access
        if is_super_admin(user):
            return True

        module_code = getattr(view, 'module_code', None)
        if not module_code:
            # Fail-closed: never allow access if view forgot to declare module_code
            return False

        # Determine required action (custom @action mapping first, then HTTP method)
        action_map = getattr(view, 'action_permission_map', {})
        view_action = getattr(view, 'action', None)
        if view_action and view_action in action_map:
            required_action = action_map[view_action]
        else:
            required_action = getattr(
                view,
                'required_permission',
                self.METHOD_PERMISSION_MAP.get(request.method),
            )

        if not required_action:
            return False

        return RolePermission.objects.filter(
            role__user_roles__user=user,
            role__is_active=True,
            module_permission__module__code=module_code,
            module_permission__module__is_active=True,
            module_permission__permission__code=required_action,
        ).exists()