import { useState } from 'react';
import axiosClient from '../api/axiosClient';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../utils/errorHelper';

export default function ProfilePage() {
  const { user, roles } = useAuth();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      const { data } = await axiosClient.post('/auth/change-password/', {
        old_password: oldPassword,
        new_password: newPassword,
      });
      setMessage(data.message);
      setOldPassword('');
      setNewPassword('');
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div style={{ maxWidth: 560 }}>
      <div className="card">
        <h3>My Profile</h3>
        <p style={{ marginTop: '0.5rem' }}><strong>Name:</strong> {user?.first_name} {user?.last_name}</p>
        <p><strong>Email:</strong> {user?.email}</p>
        <p style={{ marginTop: '0.35rem' }}>
          <strong>Roles:</strong> {roles.map((r) => <span key={r.id} className="badge badge-blue">{r.name}</span>)}
        </p>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: '1rem' }}>Change Password</h3>
        {message && <div className="alert-success">{message}</div>}
        {error && <div className="alert-error">{error}</div>}
        <form onSubmit={handleChangePassword}>
          <div className="form-group">
            <label>Current Password</label>
            <input className="input" type="password" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} required />
          </div>
          <div className="form-group">
            <label>New Password</label>
            <input className="input" type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
          </div>
          <button className="btn btn-primary">Update Password</button>
        </form>
      </div>
    </div>
  );
}