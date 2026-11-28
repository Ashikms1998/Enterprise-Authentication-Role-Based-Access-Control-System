import { Link } from 'react-router-dom';

export default function UnauthorizedPage() {
  return (
    <div className="auth-wrapper">
      <div className="auth-card" style={{ textAlign: 'center' }}>
        <h1 style={{ color: '#dc2626', fontSize: '2.5rem' }}>403</h1>
        <h2 style={{ margin: '0.5rem 0' }}>Access Denied</h2>
        <p className="auth-sub">You do not have permission to view this module.</p>
        <Link to="/" className="btn btn-primary">Back to Dashboard</Link>
      </div>
    </div>
  );
}