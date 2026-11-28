import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function DashboardPage() {
  const { user, roles, modules } = useAuth();

  return (
    <div>
      <div className="card">
        <h2>Welcome, {user?.first_name} {user?.last_name}</h2>
        <p style={{ color: '#6b7280', marginTop: '0.35rem' }}>
          Assigned Roles:{' '}
          {roles.length ? roles.map((r) => <span key={r.id} className="badge badge-blue">{r.name}</span>) : 'None'}
        </p>
      </div>

      <h3 style={{ marginBottom: '0.75rem' }}>Your Authorized Modules</h3>
      <div className="grid-cards">
        {modules.map((mod) => (
          <div key={mod.code} className="card">
            <h4>{mod.name}</h4>
            <div style={{ margin: '0.6rem 0' }}>
              {mod.permissions.map((p) => (
                <span key={p} className="badge badge-green">{p}</span>
              ))}
            </div>
            <Link to={mod.route_path} className="btn btn-primary btn-sm">
              Open {mod.name}
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}