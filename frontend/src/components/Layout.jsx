import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout() {
  const { user, roles, modules, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">Triwinz RBAC</div>
        <nav className="sidebar-nav">
          <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            Dashboard
          </NavLink>


          {modules.map((mod) => (
            <NavLink
              key={mod.code}
              to={mod.route_path}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              {mod.name}
            </NavLink>
          ))}

          <NavLink to="/profile" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            Profile & Security
          </NavLink>
        </nav>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div>
            <strong>{user?.first_name} {user?.last_name}</strong>{' '}
            <span style={{ color: '#6b7280', fontSize: '0.85rem' }}>({user?.email})</span>
          </div>
          <div className="row-gap">
            {roles.map((r) => (
              <span key={r.id} className="badge badge-blue">{r.name}</span>
            ))}
            <button onClick={handleLogout} className="btn btn-secondary btn-sm">
              Logout
            </button>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}