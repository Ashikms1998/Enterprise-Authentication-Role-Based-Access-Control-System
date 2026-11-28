#### 2. `docs/ROLE_PERMISSION_MATRIX.md`
```markdown
# Role & Permission Matrix

| Module | Super Admin | Admin | Manager | Employee | Customer |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **User Management** | View, Create, Edit, Delete | View, Create, Edit, Delete *(cannot edit/delete Super Admin)* | View | — | — |
| **Role Management** | View, Create, Edit, Delete | View, Create, Edit, Delete *(cannot edit Super Admin or escalate permissions)* | — | — | — |
| **Reports** | View, Export | View, Export | View, Export | — | — |
| **Settings** | View, Edit | View | — | — | — |
| **Products** | View, Create, Edit, Delete | View, Create, Edit, Delete | View, Create, Edit | View | View |
| **Orders** | View, Create, Edit, Cancel | View, Create, Edit, Cancel | View, Edit, Cancel | View, Edit | View, Create, Cancel *(own orders only)* |