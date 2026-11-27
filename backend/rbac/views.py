from django.db import transaction
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Module, ModulePermission, Permission, Role, RolePermission
from .permissions import HasModulePermission, is_super_admin
from .serializers import (
    AssignRolePermissionsSerializer,
    ModuleSerializer,
    PermissionSerializer,
    RoleSerializer,
)


class ModuleListView(generics.ListAPIView):
    queryset = Module.objects.filter(is_active=True).prefetch_related(
        'module_permissions__permission'
    )
    serializer_class = ModuleSerializer
    permission_classes = [HasModulePermission]
    module_code = 'role_management'
    pagination_class = None


class PermissionListView(generics.ListAPIView):
    queryset = Permission.objects.all().order_by('id')
    serializer_class = PermissionSerializer
    permission_classes = [HasModulePermission]
    module_code = 'role_management'
    pagination_class = None


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.prefetch_related(
        'role_permissions__module_permission__module',
        'role_permissions__module_permission__permission',
    ).order_by('id')
    serializer_class = RoleSerializer
    permission_classes = [HasModulePermission]
    module_code = 'role_management'
    action_permission_map = {
        'assign_permissions': 'edit',
        'toggle_status': 'edit',
    }
    filterset_fields = ['is_active', 'is_system_role']
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['id', 'name', 'created_at']

    def update(self, request, *args, **kwargs):
        role = self.get_object()
        if role.code == 'super_admin' and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can modify the Super Admin role.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if role.is_system_role and 'code' in request.data and request.data['code'] != role.code:
            return Response(
                {'detail': 'Cannot change the code of a system role.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        if role.is_system_role:
            return Response(
                {'detail': 'Default system roles cannot be deleted.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['put', 'post'], url_path='permissions')
    def assign_permissions(self, request, pk=None):
        role = self.get_object()
        if role.code == 'super_admin' and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can modify Super Admin permissions.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignRolePermissionsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mp_ids = list(set(serializer.validated_data['module_permission_ids']))

        valid_mps = list(ModulePermission.objects.filter(id__in=mp_ids))
        if len(valid_mps) != len(mp_ids):
            return Response(
                {'detail': 'One or more module_permission_ids are invalid.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Privilege Escalation Prevention: non-Super-Admin cannot grant permissions they don't hold
        if not is_super_admin(request.user):
            caller_mp_ids = set(
                RolePermission.objects.filter(
                    role__user_roles__user=request.user,
                    role__is_active=True,
                ).values_list('module_permission_id', flat=True)
            )
            if not set(mp_ids).issubset(caller_mp_ids):
                return Response(
                    {'detail': 'Privilege escalation blocked: you cannot assign permissions you do not possess.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        with transaction.atomic():
            RolePermission.objects.filter(role=role).delete()
            RolePermission.objects.bulk_create(
                [RolePermission(role=role, module_permission=mp) for mp in valid_mps]
            )

        role.refresh_from_db()
        return Response(self.get_serializer(role).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['patch'], url_path='status')
    def toggle_status(self, request, pk=None):
        role = self.get_object()
        if role.code == 'super_admin':
            return Response(
                {'detail': 'Super Admin role cannot be deactivated.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        new_status = request.data.get('is_active')
        if new_status is None:
            role.is_active = not role.is_active
        else:
            role.is_active = bool(new_status)
        role.save(update_fields=['is_active'])
        return Response(self.get_serializer(role).data, status=status.HTTP_200_OK)