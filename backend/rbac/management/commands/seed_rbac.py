from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from rbac.models import (
    Module,
    ModulePermission,
    Permission,
    Role,
    RolePermission,
    UserRole,
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds default permissions, modules, roles, and role-permission matrix'

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Seed Permissions (store created objects in a dict by 'code' for quick lookup)
        permissions_data = [
            ('view', 'View'),
            ('create', 'Create'),
            ('edit', 'Edit'),
            ('delete', 'Delete'),
            ('export', 'Export'),
            ('cancel', 'Cancel'),
        ]
        perm_objs = {}
        for code, name in permissions_data:
            perm, _ = Permission.objects.get_or_create(
                code=code,
                defaults={'name': name},
            )
            perm_objs[code] = perm

        # 2. Seed Modules (code, name, route_path, icon, display_order)
        modules_data = [
            ('user_management', 'User Management', '/users', 'users', 1),
            ('role_management', 'Role Management', '/roles', 'shield', 2),
            ('reports', 'Reports', '/reports', 'bar-chart', 3),
            ('settings', 'Settings', '/settings', 'settings', 4),
            ('products', 'Products', '/products', 'package', 5),
            ('orders', 'Orders', '/orders', 'shopping-cart', 6),
        ]
        module_objs = {}
        for code, name, route_path, icon, order in modules_data:
            module, _ = Module.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'route_path': route_path,
                    'icon': icon,
                    'display_order': order,
                    'is_active': True,
                },
            )
            module_objs[code] = module

        # 3. Seed valid ModulePermissions (the allow-list from Page 2)
        module_perm_map = {
            'user_management': ['view', 'create', 'edit', 'delete'],
            'role_management': ['view', 'create', 'edit', 'delete'],
            'reports': ['view', 'export'],
            'settings': ['view', 'edit'],
            'products': ['view', 'create', 'edit', 'delete'],
            'orders': ['view', 'create', 'edit', 'cancel'],
        }
        mod_perm_objs = {}  # key: ('module_code', 'perm_code') -> ModulePermission object
        for mod_code, perm_codes in module_perm_map.items():
            for perm_code in perm_codes:
                mp, _ = ModulePermission.objects.get_or_create(
                    module=module_objs[mod_code],
                    permission=perm_objs[perm_code],
                )
                mod_perm_objs[(mod_code, perm_code)] = mp

        # 4. Seed the 5 Default Roles
        roles_data = [
            ('super_admin', 'Super Admin', 'Complete system access'),
            ('admin', 'Admin', 'User, role and assigned permission management'),
            ('manager', 'Manager', 'Team management and reports'),
            ('employee', 'Employee', 'Assigned operational modules'),
            ('customer', 'Customer', 'Customer-specific modules'),
        ]
        role_objs = {}
        for code, name, desc in roles_data:
            role, _ = Role.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'description': desc,
                    'is_system_role': True,
                    'is_active': True,
                },
            )
            role_objs[code] = role

        # 5. Seed RolePermissions from our Matrix
        role_matrix = {
            'super_admin': module_perm_map,  # gets all valid permissions
            'admin': {
                'user_management': ['view', 'create', 'edit', 'delete'],
                'role_management': ['view', 'create', 'edit', 'delete'],
                'reports': ['view', 'export'],
                'settings': ['view'],
                'products': ['view', 'create', 'edit', 'delete'],
                'orders': ['view', 'create', 'edit', 'cancel'],
            },
            'manager': {
                'user_management': ['view'],
                'reports': ['view', 'export'],
                'products': ['view', 'create', 'edit'],
                'orders': ['view', 'edit', 'cancel'],
            },
            'employee': {
                'products': ['view'],
                'orders': ['view', 'edit'],
            },
            'customer': {
                'products': ['view'],
                'orders': ['view', 'create', 'cancel'],
            },

        }

        for role_code, modules_dict in role_matrix.items():
            role = role_objs[role_code]
            for mod_code, perm_codes in modules_dict.items():
                for perm_code in perm_codes:
                    RolePermission.objects.get_or_create(
                        role=role,
                        module_permission=mod_perm_objs[(mod_code, perm_code)],
                    )

        for su in User.objects.filter(is_superuser=True):
            UserRole.objects.get_or_create(user=su, role=role_objs['super_admin'])

        self.stdout.write(self.style.SUCCESS('RBAC seeded successfully!'))