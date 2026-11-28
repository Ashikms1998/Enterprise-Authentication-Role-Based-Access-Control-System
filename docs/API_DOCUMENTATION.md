# API Documentation

Interactive Swagger UI is available at `GET /api/docs/` and the full OpenAPI 3.0 schema is saved in `docs/openapi_schema.yaml`.

## Auth Endpoints (`/api/auth/`)
- `POST /api/auth/register/` — Register new user (public, assigns `customer` role)
- `POST /api/auth/login/` — Login & receive access/refresh JWT + dynamic RBAC data (public)
- `POST /api/auth/refresh/` — Rotate refresh token & issue new access token (public)
- `POST /api/auth/logout/` — Revoke current refresh token session (Bearer)
- `GET /api/auth/me/` — Get current user profile, active roles, modules, & permissions (Bearer)
- `POST /api/auth/change-password/` — Change password & revoke active sessions (Bearer)
- `POST /api/auth/forgot-password/` — Request password reset token (public)
- `POST /api/auth/reset-password/` — Reset password with token (public)

## User Management (`/api/users/`) — Module: `user_management`
- `GET /api/users/` — Paginated list with `?search=`, `?is_active=`, `?user_roles__role__code=`
- `POST /api/users/` — Create user & assign roles
- `GET/PATCH/DELETE /api/users/{id}/` — Retrieve, update, or delete user
- `PATCH /api/users/{id}/status/` — Activate/deactivate user (revokes sessions on disable)
- `PUT /api/users/{id}/roles/` — Assign multiple roles to a user

## RBAC Management (`/api/rbac/`) — Module: `role_management`
- `GET /api/rbac/modules/` — List active modules and valid `ModulePermission` IDs
- `GET /api/rbac/permissions/` — List atomic permissions
- `GET/POST/PATCH/DELETE /api/rbac/roles/` — Manage roles (default system roles protected from delete)
- `PUT /api/rbac/roles/{id}/permissions/` — Assign `module_permission_ids` to role
- `PATCH /api/rbac/roles/{id}/status/` — Activate/deactivate role

## Operational Modules (`/api/operations/`)
- `GET/POST/PATCH/DELETE /api/operations/products/` — Module: `products`
- `GET/POST/PATCH /api/operations/orders/` & `POST /api/operations/orders/{id}/cancel/` — Module: `orders` (Customer scoped to own orders)
- `GET /api/operations/reports/` & `GET /api/operations/reports/export/` — Module: `reports` (`view`, `export` CSV)
- `GET/POST/PATCH /api/operations/settings/` — Module: `settings` (`view`, `edit`)