import { useCallback, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../utils/errorHelper';

export default function UsersPage() {
  const { hasPermission, refreshUser, user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Modal state: null | 'create' | 'edit' | 'roles'
  const [modalMode, setModalMode] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);
  const [form, setForm] = useState({ email: '', first_name: '', last_name: '', password: '', role_ids: [] });

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = { page };
      if (search) params.search = search;
      if (statusFilter !== '') params.is_active = statusFilter;
      const { data } = await axiosClient.get('/users/', { params });
      setUsers(data.results || []);
      setCount(data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    if (hasPermission('role_management', 'view')) {
      axiosClient.get('/rbac/roles/', { params: { page_size: 100 } })
        .then(({ data }) => setRoles(data.results || data))
        .catch(() => {});
    }
  }, [hasPermission]);

  const toggleRoleInForm = (roleId) => {
    setForm((prev) => {
      const exists = prev.role_ids.includes(roleId);
      return {
        ...prev,
        role_ids: exists ? prev.role_ids.filter((id) => id !== roleId) : [...prev.role_ids, roleId],
      };
    });
  };

  const openCreate = () => {
    setSelectedUser(null);
    setForm({ email: '', first_name: '', last_name: '', password: '', role_ids: [] });
    setError('');
    setModalMode('create');
  };

  const openEdit = (u) => {
    setSelectedUser(u);
    setForm({ email: u.email, first_name: u.first_name, last_name: u.last_name, password: '', role_ids: u.role_ids || [] });
    setError('');
    setModalMode('edit');
  };

  const openAssignRoles = (u) => {
    setSelectedUser(u);
    setForm({ ...form, role_ids: u.role_ids || [] });
    setError('');
    setModalMode('roles');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (modalMode === 'create') {
        await axiosClient.post('/users/', form);
      } else if (modalMode === 'edit') {
        await axiosClient.patch(`/users/${selectedUser.id}/`, {
          email: form.email,
          first_name: form.first_name,
          last_name: form.last_name,
        });
      } else if (modalMode === 'roles') {
        await axiosClient.put(`/users/${selectedUser.id}/roles/`, { role_ids: form.role_ids });
        if (selectedUser.id === currentUser?.id) await refreshUser();
      }
      setModalMode(null);
      fetchUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleToggleStatus = async (u) => {
    setError('');
    try {
      await axiosClient.patch(`/users/${u.id}/status/`, { is_active: !u.is_active });
      fetchUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (u) => {
    if (!window.confirm(`Delete user ${u.email}?`)) return;
    setError('');
    try {
      await axiosClient.delete(`/users/${u.id}/`);
      fetchUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const totalPages = Math.max(1, Math.ceil(count / 10));

  return (
    <div className="card">
      <div className="row-between">
        <h2>User Management</h2>
        <Can module="user_management" action="create">
          <button className="btn btn-primary" onClick={openCreate}>+ Create User</button>
        </Can>
      </div>

      <div className="row-gap" style={{ marginBottom: '1rem' }}>
        <input
          className="input"
          style={{ maxWidth: 260 }}
          placeholder="Search name or email..."
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(1); }}
        />
        <select
          style={{ maxWidth: 160 }}
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
        >
          <option value="">All Statuses</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Email</th>
              <th>Roles</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="6">Loading...</td></tr>
            ) : users.length === 0 ? (
              <tr><td colSpan="6">No users found.</td></tr>
            ) : (
              users.map((u) => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td>{u.first_name} {u.last_name}</td>
                  <td>{u.email}</td>
                  <td>
                    {u.roles?.map((r) => (
                      <span key={r.id} className="badge badge-blue">{r.name}</span>
                    ))}
                  </td>
                  <td>
                    <span className={`badge ${u.is_active ? 'badge-green' : 'badge-red'}`}>
                      {u.is_active ? 'Active' : 'Disabled'}
                    </span>
                  </td>
                  <td className="row-gap">
                    <Can module="user_management" action="edit">
                      <button className="btn btn-secondary btn-sm" onClick={() => openEdit(u)}>Edit</button>
                      {roles.length > 0 && (
                        <button className="btn btn-primary btn-sm" onClick={() => openAssignRoles(u)}>Roles</button>
                      )}
                      <button className="btn btn-secondary btn-sm" onClick={() => handleToggleStatus(u)}>
                        {u.is_active ? 'Disable' : 'Activate'}
                      </button>
                    </Can>
                    <Can module="user_management" action="delete">
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(u)}>Delete</button>
                    </Can>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="row-between" style={{ marginTop: '1rem' }}>
        <span style={{ fontSize: '0.85rem', color: '#6b7280' }}>
          Page {page} of {totalPages} ({count} total)
        </span>
        <div className="row-gap">
          <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</button>
          <button className="btn btn-secondary btn-sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      </div>

      {modalMode && (
        <div className="modal-backdrop">
          <div className="modal-box">
            <h3 style={{ marginBottom: '1rem' }}>
              {modalMode === 'create' ? 'Create User' : modalMode === 'edit' ? 'Edit User' : `Assign Roles: ${selectedUser?.email}`}
            </h3>
            {error && <div className="alert-error">{error}</div>}
            <form onSubmit={handleSubmit}>
              {(modalMode === 'create' || modalMode === 'edit') && (
                <>
                  <div className="form-group">
                    <label>First Name</label>
                    <input className="input" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} required />
                  </div>
                  <div className="form-group">
                    <label>Last Name</label>
                    <input className="input" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} required />
                  </div>
                  <div className="form-group">
                    <label>Email</label>
                    <input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
                  </div>
                </>
              )}

              {modalMode === 'create' && (
                <div className="form-group">
                  <label>Password</label>
                  <input className="input" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
                </div>
              )}

              {(modalMode === 'create' || modalMode === 'roles') && (
                <div className="form-group">
                  <label>Assign Roles (Multiple Allowed)</label>
                  {roles.map((r) => (
                    <label key={r.id} style={{ display: 'flex', gap: '0.5rem', fontWeight: 400, marginBottom: '0.35rem' }}>
                      <input
                        type="checkbox"
                        checked={form.role_ids.includes(r.id)}
                        onChange={() => toggleRoleInForm(r.id)}
                      />
                      {r.name} ({r.code})
                    </label>
                  ))}
                </div>
              )}

              <div className="row-gap" style={{ justifyContent: 'flex-end', marginTop: '1rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalMode(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}