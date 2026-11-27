from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from rbac.models import Role, UserRole
from rbac.permissions import HasModulePermission, is_super_admin
from .models import TokenSession
from .serializers import (
    AdminCreateUserSerializer,
    AssignUserRolesSerializer,
    UserManagementSerializer,
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.prefetch_related('user_roles__role').order_by('-created_at')
    permission_classes = [HasModulePermission]
    module_code = 'user_management'
    action_permission_map = {
        'toggle_status': 'edit',
        'assign_roles': 'edit',
    }
    filterset_fields = ['is_active', 'user_roles__role__code']
    search_fields = ['email', 'first_name', 'last_name']
    ordering_fields = ['id', 'email', 'first_name', 'created_at']

    def filter_queryset(self, queryset):
        return super().filter_queryset(queryset).distinct()

    def get_serializer_class(self):
        if self.action == 'create':
            return AdminCreateUserSerializer
        return UserManagementSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        # Privilege escalation check: only Super Admin can create a user with super_admin role
        roles = serializer.validated_data.get('role_ids', [])
        if any(r.code == 'super_admin' for r in roles) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can assign the Super Admin role.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        user = serializer.save()
        user = self.get_queryset().get(pk=user.pk)
        return Response(UserManagementSerializer(user).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        target_user = self.get_object()
        if is_super_admin(target_user) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can modify a Super Admin account.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if target_user.id == request.user.id and request.data.get('is_active') is False:
            return Response(
                {'detail': 'You cannot deactivate your own account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = super().update(request, *args, **kwargs)
        target_user.refresh_from_db()
        if not target_user.is_active:
            TokenSession.objects.filter(user=target_user, is_revoked=False).update(is_revoked=True)
        return response

    def destroy(self, request, *args, **kwargs):
        target_user = self.get_object()
        if target_user.id == request.user.id:
            return Response(
                {'detail': 'You cannot delete your own account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if is_super_admin(target_user) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can delete a Super Admin account.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['patch'], url_path='status')
    def toggle_status(self, request, pk=None):
        target_user = self.get_object()
        if target_user.id == request.user.id:
            return Response(
                {'detail': 'You cannot deactivate your own account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if is_super_admin(target_user) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can change a Super Admin account status.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        new_status = request.data.get('is_active')
        target_user.is_active = (not target_user.is_active) if new_status is None else bool(new_status)
        target_user.save(update_fields=['is_active'])

        if not target_user.is_active:
            TokenSession.objects.filter(user=target_user, is_revoked=False).update(is_revoked=True)

        return Response(UserManagementSerializer(target_user).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['put', 'post'], url_path='roles')
    def assign_roles(self, request, pk=None):
        target_user = self.get_object()
        if is_super_admin(target_user) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can change roles of a Super Admin user.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignUserRolesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        unique_role_ids = list(set(serializer.validated_data['role_ids']))

        roles = list(Role.objects.filter(id__in=unique_role_ids, is_active=True))
        if len(roles) != len(unique_role_ids):
            return Response(
                {'detail': 'One or more role_ids are invalid or inactive.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if any(r.code == 'super_admin' for r in roles) and not is_super_admin(request.user):
            return Response(
                {'detail': 'Only Super Admin can assign the Super Admin role.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        with transaction.atomic():
            UserRole.objects.filter(user=target_user).delete()
            UserRole.objects.bulk_create(
                [UserRole(user=target_user, role=role, assigned_by=request.user) for role in roles]
            )

        target_user = self.get_queryset().get(pk=target_user.pk)
        return Response(UserManagementSerializer(target_user).data, status=status.HTTP_200_OK)