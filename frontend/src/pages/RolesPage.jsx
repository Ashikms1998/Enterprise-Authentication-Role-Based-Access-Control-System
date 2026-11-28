import { useCallback, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../utils/errorHelper';

export default function RolesPage() {
  const { refreshUser } = useAuth();
  const [roles, setRoles] = useState([]);
  const [modulesCatalog, setModulesCatalog] = useState([]);
  const [error, setError] = useState('');

  // Modal: null | 'create' | 'edit' | 'permissions'
  const [modalMode, setModalMode] = useState(null);
  const [selectedRole, setSelectedRole] = useState(null);
  const [form, setForm] = useState({ name: '', description: '' });
  const [selectedMpIds, setSelectedMpIds] = useState([]);

  const fetchData = useCallback(async () => {
    setError('');
    try {
      const [rolesRes, modsRes] = await Promise.all([
        axiosClient.get('/rbac/roles/', { params: { page_size: 100 } }),
        axiosClient.get('/rbac/modules/'),
      ]);
      setRoles(rolesRes.data.results || rolesRes.data);
      setModulesCatalog(modsRes.data || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const openCreate = () => {
    setSelectedRole(null);
    setForm({ name: '', description: '' });
    setError('');
    setModalMode('create');
  };

  const openEdit = (role) => {
    setSelectedRole(role);
    setForm({ name: role.name, description: role.description || '' });
    setError('');
    setModalMode('edit');
  };

  const openPermissions = (role) => {
    setSelectedRole(role);
    setSelectedMpIds(role.module_permission_ids || []);
    setError('');
    setModalMode('permissions');
  };

  const toggleMp = (mpId) => {
    setSelectedMpIds((prev) =>
      prev.includes(mpId) ? prev.filter((id) => id !== mpId) : [...prev, mpId]
    );
  };

  const handleSaveRole = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (modalMode === 'create') {
        await axiosClient.post('/rbac/roles/', form);
      } else if (modalMode === 'edit') {
        await axiosClient.patch(`/rbac/roles/${selectedRole.id}/`, form);
      }
      setModalMode(null);
      fetchData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSavePermissions = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await axiosClient.put(`/rbac/roles/${selectedRole.id}/permissions/`, {
        module_permission_ids: selectedMpIds,
      });
      setModalMode(null);
      await fetchData();
      await refreshUser(); // Reflect any permission changes immediately in sidebar
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleToggleStatus = async (role) => {
    setError('');
    try {
      await axiosClient.patch(`/rbac/roles/${role.id}/status/`, { is_active: !role.is_active });
      await fetchData();
      await refreshUser();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (role) => {
    if (!window.confirm(`Delete role "${role.name}"?`)) return;
    setError('');
    try {
      await axiosClient.delete(`/rbac/roles/${role.id}/`);
      fetchData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="card">
      <div className="row-between">
        <h2>Role & Permission Management</h2>
        <Can module="role_management" action="create">
          <button className="btn btn-primary" onClick={openCreate}>+ Create Dynamic Role</button>
        </Can>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Role</th>
              <th>Code</th>
              <th>Status</th>
              <th>Permissions</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {roles.map((role) => (
              <tr key={role.id}>
                <td>
                  <strong>{role.name}</strong>{' '}
                  {role.is_system_role && <span className="badge badge-gray">System</span>}
                </td>
                <td><code>{role.code}</code></td>
                <td>
                  <span className={`badge ${role.is_active ? 'badge-green' : 'badge-red'}`}>
                    {role.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td>
                  <span className="badge badge-blue">
                    {role.module_permission_ids?.length || 0} granted
                  </span>
                </td>
                <td className="row-gap">
                  <Can module="role_management" action="edit">
                    <button className="btn btn-primary btn-sm" onClick={() => openPermissions(role)}>
                      Permissions
                    </button>
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(role)}>
                      Edit
                    </button>
                    {role.code !== 'super_admin' && (
                      <button className="btn btn-secondary btn-sm" onClick={() => handleToggleStatus(role)}>
                        {role.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </Can>
                  <Can module="role_management" action="delete">
                    {!role.is_system_role && (
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(role)}>
                        Delete
                      </button>
                    )}
                  </Can>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {(modalMode === 'create' || modalMode === 'edit') && (
        <div className="modal-backdrop">
          <div className="modal-box">
            <h3 style={{ marginBottom: '1rem' }}>{modalMode === 'create' ? 'Create Role' : 'Edit Role'}</h3>
            {error && <div className="alert-error">{error}</div>}
            <form onSubmit={handleSaveRole}>
              <div className="form-group">
                <label>Role Name</label>
                <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea className="input" rows="3" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <div className="row-gap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalMode(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {modalMode === 'permissions' && (
        <div className="modal-backdrop">
          <div className="modal-box">
            <h3 style={{ marginBottom: '1rem' }}>Configure Permissions: {selectedRole?.name}</h3>
            {error && <div className="alert-error">{error}</div>}
            <form onSubmit={handleSavePermissions}>
              {modulesCatalog.map((mod) => (
                <div key={mod.id} style={{ padding: '0.75rem', border: '1px solid #e5e7eb', borderRadius: 6, marginBottom: '0.65rem' }}>
                  <strong style={{ display: 'block', marginBottom: '0.4rem' }}>{mod.name}</strong>
                  <div className="row-gap">
                    {mod.available_permissions.map((ap) => (
                      <label key={ap.id} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem', marginRight: '0.75rem' }}>
                        <input
                          type="checkbox"
                          checked={selectedMpIds.includes(ap.id)}
                          onChange={() => toggleMp(ap.id)}
                        />
                        {ap.name}
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              <div className="row-gap" style={{ justifyContent: 'flex-end', marginTop: '1rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalMode(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Permissions</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}