from .models import ModulePermission, Role, RolePermission


def get_user_rbac_data(user):
    active_roles = Role.objects.filter(user_roles__user=user, is_active=True).distinct()

    # If superuser, give all active module permissions; otherwise query through active roles
    if user.is_superuser:
        mod_perms = ModulePermission.objects.filter(
            module__is_active=True
        ).select_related('module', 'permission')
    else:
        role_perms = RolePermission.objects.filter(
            role__in=active_roles,
            module_permission__module__is_active=True,
        ).select_related('module_permission__module', 'module_permission__permission')
        mod_perms = [rp.module_permission for rp in role_perms]

    modules_dict = {}
    permissions_map = {}

    for mp in mod_perms:
        mod = mp.module
        perm_code = mp.permission.code

        # Build permissions map: {'products': ['view', 'create']}
        perm_list = permissions_map.setdefault(mod.code, [])
        if perm_code not in perm_list:
            perm_list.append(perm_code)

        # Build module metadata for React sidebar
        if mod.code not in modules_dict:
            modules_dict[mod.code] = {
                'code': mod.code,
                'name': mod.name,
                'route_path': mod.route_path,
                'icon': mod.icon,
                'display_order': mod.display_order,
                'permissions': perm_list,
            }

    # Sort sidebar modules by display_order
    sorted_modules = sorted(modules_dict.values(), key=lambda m: m['display_order'])

    return {
        'roles': [{'id': r.id, 'code': r.code, 'name': r.name} for r in active_roles],
        'modules': sorted_modules,
        'permissions': permissions_map,
    }