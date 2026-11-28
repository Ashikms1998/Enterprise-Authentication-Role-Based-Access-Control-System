from rest_framework import serializers

from .models import Module, ModulePermission, Permission, Role


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ['id', 'name', 'code', 'description']


class ModulePermissionItemSerializer(serializers.ModelSerializer):
    permission_id = serializers.IntegerField(source='permission.id', read_only=True)
    code = serializers.CharField(source='permission.code', read_only=True)
    name = serializers.CharField(source='permission.name', read_only=True)

    class Meta:
        model = ModulePermission
        fields = ['id', 'permission_id', 'code', 'name']


class ModuleSerializer(serializers.ModelSerializer):
    available_permissions = ModulePermissionItemSerializer(
        source='module_permissions', many=True, read_only=True
    )

    class Meta:
        model = Module
        fields = [
            'id',
            'name',
            'code',
            'route_path',
            'icon',
            'display_order',
            'is_active',
            'available_permissions',
        ]


class RoleSerializer(serializers.ModelSerializer):
    module_permission_ids = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = [
            'id',
            'name',
            'code',
            'description',
            'is_active',
            'is_system_role',
            'created_at',
            'updated_at',
            'module_permission_ids',
            'permissions',
        ]
        read_only_fields = ['is_system_role', 'created_at', 'updated_at']
        extra_kwargs = {'code': {'required': False}}

    def get_module_permission_ids(self, obj) -> list[int]:
        return [rp.module_permission_id for rp in obj.role_permissions.all()]

    def get_permissions(self, obj) -> dict:
        grouped = {}
        for rp in obj.role_permissions.all():
            mod = rp.module_permission.module
            perm = rp.module_permission.permission
            grouped.setdefault(mod.code, []).append(perm.code)
        return grouped

    def validate(self, attrs):
        name = attrs.get('name')
        code = attrs.get('code')
        if not self.instance and not code and name:
            code = name.strip().lower().replace(' ', '_')
            attrs['code'] = code
        elif code:
            attrs['code'] = code.strip().lower().replace(' ', '_')

        if attrs.get('code') and Role.objects.filter(code=attrs['code']).exclude(
            pk=self.instance.pk if self.instance else None
        ).exists():
            raise serializers.ValidationError({'code': 'A role with this code already exists.'})
        return attrs


class AssignRolePermissionsSerializer(serializers.Serializer):
    module_permission_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=True,
    )