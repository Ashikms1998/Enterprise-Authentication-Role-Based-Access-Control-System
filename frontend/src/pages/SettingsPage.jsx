import { useCallback, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';
import Can from '../components/Can';
import { getErrorMessage } from '../utils/errorHelper';

export default function SettingsPage() {
  const [settings, setSettings] = useState([]);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ key: '', value: '', description: '' });

  const fetchSettings = useCallback(async () => {
    setError('');
    try {
      const { data } = await axiosClient.get('/operations/settings/');
      setSettings(data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  const openEdit = (s) => {
    setEditing(s);
    setForm({ key: s.key, value: s.value, description: s.description || '' });
    setModalOpen(true);
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ key: '', value: '', description: '' });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editing) {
        await axiosClient.patch(`/operations/settings/${editing.id}/`, {
          value: form.value,
          description: form.description,
        });
      } else {
        await axiosClient.post('/operations/settings/', form);
      }
      setModalOpen(false);
      fetchSettings();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="card">
      <div className="row-between">
        <h2>System Settings</h2>
        <Can module="settings" action="edit">
          <button className="btn btn-primary" onClick={openCreate}>+ Add Setting</button>
        </Can>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Key</th>
              <th>Value</th>
              <th>Description</th>
              <th>Updated By</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {settings.length === 0 ? (
              <tr><td colSpan="5">No settings found.</td></tr>
            ) : settings.map((s) => (
              <tr key={s.id}>
                <td><code>{s.key}</code></td>
                <td><strong>{s.value}</strong></td>
                <td>{s.description}</td>
                <td>{s.updated_by_email || '-'}</td>
                <td>
                  <Can module="settings" action="edit">
                    <button className="btn btn-secondary btn-sm" onClick={() => openEdit(s)}>Edit</button>
                  </Can>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {modalOpen && (
        <div className="modal-backdrop">
          <div className="modal-box">
            <h3 style={{ marginBottom: '1rem' }}>{editing ? `Edit Setting: ${editing.key}` : 'Add Setting'}</h3>
            <form onSubmit={handleSubmit}>
              {!editing && (
                <div className="form-group">
                  <label>Key</label>
                  <input className="input" value={form.key} onChange={(e) => setForm({ ...form, key: e.target.value })} required />
                </div>
              )}
              <div className="form-group">
                <label>Value</label>
                <input className="input" value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea className="input" rows="2" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <div className="row-gap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}