import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import UnauthorizedPage from './pages/UnauthorizedPage';
import RolesPage from './pages/RolesPage';
import UsersPage from './pages/UsersPage';
import ProfilePage from './pages/ProfilePage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/unauthorized" element={<UnauthorizedPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />


          <Route element={<ProtectedRoute />}>
            <Route element={<Layout />}>
              <Route path="/" element={<DashboardPage />} />
               <Route path="/profile" element={<ProfilePage />} />

              <Route element={<ProtectedRoute requiredModule="user_management" />}>
                <Route path="/users" element={<UsersPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredModule="role_management" />}>
                <Route path="/roles" element={<RolesPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredModule="products" />}>
                <Route path="/products" element={<div className="card">Products (Next)</div>} />
              </Route>
              <Route element={<ProtectedRoute requiredModule="orders" />}>
                <Route path="/orders" element={<div className="card">Orders (Next)</div>} />
              </Route>
              <Route element={<ProtectedRoute requiredModule="reports" />}>
                <Route path="/reports" element={<div className="card">Reports (Next)</div>} />
              </Route>
              <Route element={<ProtectedRoute requiredModule="settings" />}>
                <Route path="/settings" element={<div className="card">Settings (Next)</div>} />
              </Route>
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}