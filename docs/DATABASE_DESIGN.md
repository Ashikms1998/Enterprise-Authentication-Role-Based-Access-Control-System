# Database Design & Relationships (MySQL 8.0)

The database (`enterprise_rbac`) follows 3NF normalization with foreign keys, composite unique constraints, and indexes on lookup fields (`email`, `code`, `jti`, `token_hash`, `sku`).

## Core Tables
1. **users**: Custom `AbstractBaseUser` using `email` (unique, indexed) as the login identifier, `is_active` for account enable/disable, and PBKDF2 hashed passwords.
2. **token_sessions**: Tracks issued JWT refresh tokens (`jti` unique/indexed), `is_revoked`, `expires_at`, `ip_address`, `user_agent` for logout and rotation.
3. **password_reset_tokens**: Stores SHA-256 hashes of one-time password reset tokens with 30-minute expiration.
4. **roles**: System and dynamically created roles (`super_admin`, `admin`, `manager`, `employee`, `customer`, plus custom roles) with `is_active` and `is_system_role`.
5. **modules**: Application modules (`user_management`, `role_management`, `reports`, `settings`, `products`, `orders`) with `route_path` and `display_order` for dynamic sidebar generation.
6. **permissions**: Atomic actions (`view`, `create`, `edit`, `delete`, `export`, `cancel`).
7. **module_permissions**: Allow-list of valid `(module_id, permission_id)` pairs (e.g., Reports supports only `view` & `export`; Orders supports `view`, `create`, `edit`, `cancel`). Unique constraint on `(module_id, permission_id)`.
8. **role_permissions**: Maps `role_id` to `module_permission_id`. Unique constraint on `(role_id, module_permission_id)`.
9. **user_roles**: Many-to-Many bridge between `users` and `roles` (supports multiple roles per user) with `assigned_by` audit tracking. Unique constraint on `(user_id, role_id)`.
10. **products / orders / system_settings**: Operational modules enforcing RBAC and customer IDOR ownership checks.

## ER Diagram (Mermaid)
*(Visual Workbench export also available in `docs/er_diagram.png`.)*

```mermaid
erDiagram
    USERS ||--o{ TOKEN_SESSIONS : has
    USERS ||--o{ PASSWORD_RESET_TOKENS : requests
    USERS ||--o{ USER_ROLES : assigned
    ROLES ||--o{ USER_ROLES : granted_to
    ROLES ||--o{ ROLE_PERMISSIONS : has
    MODULE_PERMISSIONS ||--o{ ROLE_PERMISSIONS : granted_via
    MODULES ||--o{ MODULE_PERMISSIONS : defines
    PERMISSIONS ||--o{ MODULE_PERMISSIONS : action_in
    USERS ||--o{ ORDERS : places
    PRODUCTS ||--o{ ORDERS : ordered_in