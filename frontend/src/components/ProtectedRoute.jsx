import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ requiredModule, children }) {
  const { isAuthenticated, loading, hasModuleAccess } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="auth-wrapper">Loading session...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (requiredModule && !hasModuleAccess(requiredModule)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return children ? children : <Outlet />;
}