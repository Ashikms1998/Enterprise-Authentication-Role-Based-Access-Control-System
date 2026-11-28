from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from operations.models import Order, Product, SystemSetting
from rbac.models import ModulePermission, Role, RolePermission, UserRole

User = get_user_model()


class EnterpriseRBACSecurityTests(APITestCase):
    def setUp(self):
        call_command('seed_rbac')

        self.super_admin = self._create_user_with_role('super@test.com', 'super_admin', is_superuser=True)
        self.admin = self._create_user_with_role('admin@test.com', 'admin')
        self.manager = self._create_user_with_role('manager@test.com', 'manager')
        self.employee = self._create_user_with_role('employee@test.com', 'employee')
        self.customer_a = self._create_user_with_role('cust_a@test.com', 'customer')
        self.customer_b = self._create_user_with_role('cust_b@test.com', 'customer')

        self.product = Product.objects.create(
            name='Test Mouse', sku='TM-01', price='25.00', stock=10, created_by=self.super_admin
        )
        self.setting = SystemSetting.objects.create(
            key='site_name', value='Triwinz', updated_by=self.super_admin
        )
        self.order_a = Order.objects.create(
            customer=self.customer_a, product=self.product, quantity=1, total_price='25.00'
        )

    def _create_user_with_role(self, email, role_code, is_superuser=False):
        if is_superuser:
            user = User.objects.create_superuser(
                email=email, password='StrongPass123!', first_name='Test', last_name=role_code
            )
        else:
            user = User.objects.create_user(
                email=email, password='StrongPass123!', first_name='Test', last_name=role_code
            )
        role = Role.objects.get(code=role_code)
        UserRole.objects.get_or_create(user=user, role=role)
        return user

    def _login(self, email, password='StrongPass123!'):
        res = self.client.post('/api/auth/login/', {'email': email, 'password': password}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data['access'], res.data['refresh']

    def _auth(self, access_token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

    # Scenario 1: Super Admin can access all authorized modules
    def test_01_super_admin_full_access(self):
        access, _ = self._login('super@test.com')
        self._auth(access)
        for url in [
            '/api/users/',
            '/api/rbac/roles/',
            '/api/operations/reports/',
            '/api/operations/settings/',
            '/api/operations/products/',
            '/api/operations/orders/',
        ]:
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_200_OK, f'Failed on {url}')

    # Scenario 2: Admin cannot access Super Admin-only functionalities
    def test_02_admin_blocked_from_super_admin_actions(self):
        access, _ = self._login('admin@test.com')
        self._auth(access)
        # Cannot delete Super Admin user
        res_del = self.client.delete(f'/api/users/{self.super_admin.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_403_FORBIDDEN)
        # Cannot edit System Settings
        res_set = self.client.patch(f'/api/operations/settings/{self.setting.id}/', {'value': 'X'}, format='json')
        self.assertEqual(res_set.status_code, status.HTTP_403_FORBIDDEN)

    # Scenario 3: Manager cannot access role management without permission
    def test_03_manager_blocked_from_role_management(self):
        access, _ = self._login('manager@test.com')
        self._auth(access)
        res = self.client.get('/api/rbac/roles/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # Scenario 4: Employee cannot access manager-only modules
    def test_04_employee_blocked_from_manager_modules(self):
        access, _ = self._login('employee@test.com')
        self._auth(access)
        self.assertEqual(self.client.get('/api/operations/reports/').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get('/api/users/').status_code, status.HTTP_403_FORBIDDEN)

    # Scenario 5: Customer cannot access internal modules + IDOR protection
    def test_05_customer_restricted_and_idor_blocked(self):
        access_b, _ = self._login('cust_b@test.com')
        self._auth(access_b)
        for url in ['/api/users/', '/api/rbac/roles/', '/api/operations/reports/', '/api/operations/settings/']:
            self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)
        # Cannot create products
        self.assertEqual(
            self.client.post('/api/operations/products/', {'name': 'X', 'sku': 'X1', 'price': '10.00'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # IDOR check: Customer B cannot access Customer A's order
        self.assertEqual(self.client.get(f'/api/operations/orders/{self.order_a.id}/').status_code, status.HTTP_404_NOT_FOUND)

    # Scenario 6: Restricted APIs cannot be accessed unauthenticated
    def test_06_unauthenticated_blocked(self):
        self.client.credentials()
        for url in ['/api/auth/me/', '/api/users/', '/api/rbac/roles/', '/api/operations/orders/']:
            self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

    # Scenario 8: Expired access token can be refreshed appropriately
    def test_08_expired_access_token_refresh(self):
        _, refresh = self._login('customer@test.com') if False else self._login('cust_a@test.com')
        expired_access = AccessToken.for_user(self.customer_a)
        expired_access.set_exp(lifetime=timedelta(seconds=-10))
        self._auth(str(expired_access))
        self.assertEqual(self.client.get('/api/auth/me/').status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials()
        refresh_res = self.client.post('/api/auth/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self._auth(refresh_res.data['access'])
        self.assertEqual(self.client.get('/api/auth/me/').status_code, status.HTTP_200_OK)

    # Scenario 9: Revoked refresh tokens cannot be reused
    def test_09_revoked_refresh_token_blocked(self):
        access, refresh = self._login('cust_a@test.com')
        self._auth(access)
        logout_res = self.client.post('/api/auth/logout/', {'refresh': refresh}, format='json')
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        self.client.credentials()
        reuse_res = self.client.post('/api/auth/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(reuse_res.status_code, status.HTTP_401_UNAUTHORIZED)

    # Scenario 10: Permission changes reflected in subsequent checks
    def test_10_dynamic_permission_change_reflected(self):
        mgr_access, _ = self._login('manager@test.com')
        self._auth(mgr_access)
        self.assertEqual(self.client.get('/api/rbac/roles/').status_code, status.HTTP_403_FORBIDDEN)

        # Grant role_management:view to manager role
        mgr_role = Role.objects.get(code='manager')
        mp = ModulePermission.objects.get(module__code='role_management', permission__code='view')
        RolePermission.objects.create(role=mgr_role, module_permission=mp)
        self.assertEqual(self.client.get('/api/rbac/roles/').status_code, status.HTTP_200_OK)

        # Revoke it -> immediately 403 again
        RolePermission.objects.filter(role=mgr_role, module_permission=mp).delete()
        self.assertEqual(self.client.get('/api/rbac/roles/').status_code, status.HTTP_403_FORBIDDEN)

    # Scenario 11: Disabled users cannot access protected resources
    def test_11_disabled_user_blocked(self):
        access, refresh = self._login('employee@test.com')
        self.employee.is_active = False
        self.employee.save(update_fields=['is_active'])

        self._auth(access)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.credentials()
        self.assertEqual(self.client.post('/api/auth/refresh/', {'refresh': refresh}, format='json').status_code, status.HTTP_403_FORBIDDEN)

    # Scenario 12: Users cannot assign themselves higher privileges
    def test_12_privilege_escalation_prevented(self):
        # Register passing role='super_admin' -> still gets only customer
        reg_res = self.client.post('/api/auth/register/', {
            'email': 'hacker@test.com',
            'first_name': 'Hack',
            'last_name': 'Er',
            'password': 'StrongPass123!',
            'role': 'super_admin',
            'is_superuser': True,
        }, format='json')
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)
        hacker = User.objects.get(email='hacker@test.com')
        self.assertFalse(hacker.is_superuser)
        self.assertEqual(list(hacker.user_roles.values_list('role__code', flat=True)), ['customer'])

        # Admin cannot assign super_admin role or grant settings:edit
        admin_access, _ = self._login('admin@test.com')
        self._auth(admin_access)
        sa_role = Role.objects.get(code='super_admin')
        self.assertEqual(
            self.client.put(f'/api/users/{self.employee.id}/roles/', {'role_ids': [sa_role.id]}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        settings_edit_mp = ModulePermission.objects.get(module__code='settings', permission__code='edit')
        emp_role = Role.objects.get(code='employee')
        self.assertEqual(
            self.client.put(f'/api/rbac/roles/{emp_role.id}/permissions/', {'module_permission_ids': [settings_edit_mp.id]}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )