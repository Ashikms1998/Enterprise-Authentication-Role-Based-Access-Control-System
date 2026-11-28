# Authentication & Authorization Architecture

## 1. JWT Authentication & Session Flow
1. **Registration (`POST /api/auth/register/`)**: Validates input + Django password rules, hashes password via `User.objects.create_user()`, ignores any client-supplied role fields, and assigns the default `customer` role.
2. **Login (`POST /api/auth/login/`)**: Verifies email + password hash, rejects disabled accounts (`is_active=False` -> 403), generates a 15-minute Access JWT and 7-day Refresh JWT, records a `TokenSession` (`jti`, IP, user-agent, expiry), and returns user info + dynamic RBAC `roles`, `modules`, and `permissions`.
3. **API Requests**: React attaches `Authorization: Bearer <access_token>`. DRF's `JWTAuthentication` verifies the signature, expiry, and `user.is_active`.
4. **Automatic Token Renewal (`POST /api/auth/refresh/`)**: React's Axios response interceptor catches `401` using a shared `refreshPromise` lock (preventing duplicate refresh calls on concurrent requests), calls `/api/auth/refresh/`, rotates the refresh token (old `TokenSession.is_revoked = True`, new `TokenSession` created), and retries the original request. If an already-revoked refresh token is reused, all active sessions for that user are revoked.
5. **Logout (`POST /api/auth/logout/`)**: Marks the user's `TokenSession` as `is_revoked = True` in MySQL and clears client storage.
6. **Forgot / Reset / Change Password**: Generates cryptographically random tokens stored as SHA-256 hashes with 30-min expiration and invalidates active refresh sessions upon password update.

## 2. Dynamic RBAC Authorization Flow
- **Backend (`rbac/permissions.py`)**: A single reusable `HasModulePermission` class maps HTTP methods (`GET->view`, `POST->create`, `PUT/PATCH->edit`, `DELETE->delete`) or custom `@action` mappings (`cancel`, `export`) to the view's `module_code`. It evaluates permissions dynamically against active `UserRole` -> `Role` (`is_active=True`) -> `RolePermission` -> `ModulePermission` rows on every request.
- **Privilege Escalation & IDOR**:
  - Non-Super-Admins cannot modify Super Admin accounts/roles, assign `super_admin`, or grant permissions they do not possess.
  - Customers querying `/api/operations/orders/` are scoped to `customer=request.user`, blocking IDOR access to other customers' orders.
- **Frontend (`AuthContext`, `Layout`, `ProtectedRoute`, `<Can>`)**: Never hardcodes role-to-module rules. Sidebar navigation, route access (`ProtectedRoute`), and action buttons (`<Can>`) are driven exclusively by `/api/auth/me/`.