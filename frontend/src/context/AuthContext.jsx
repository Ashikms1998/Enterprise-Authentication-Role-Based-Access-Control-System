import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import axiosClient from '../api/axiosClient';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [roles, setRoles] = useState([]);
  const [modules, setModules] = useState([]);
  const [permissions, setPermissions] = useState({});
  const [loading, setLoading] = useState(true);

  const clearAuthState = useCallback(() => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
    setRoles([]);
    setModules([]);
    setPermissions({});
  }, []);

  const fetchMe = useCallback(async () => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      setLoading(false);
      return;
    }

    try {
      const { data } = await axiosClient.get('/auth/me/');
      setUser(data.user);
      setRoles(data.roles || []);
      setModules(data.modules || []);
      setPermissions(data.permissions || {});
    } catch {
      clearAuthState();
    } finally {
      setLoading(false);
    }
  }, [clearAuthState]);

  // Runs once when react app first mount
  useEffect(() => {
    fetchMe();
  }, [fetchMe]);

  const login = async (email, password) => {
    const { data } = await axiosClient.post('/auth/login/', { email, password });
    localStorage.setItem('access_token', data.access);
    localStorage.setItem('refresh_token', data.refresh);
    setUser(data.user);
    setRoles(data.roles || []);
    setModules(data.modules || []);
    setPermissions(data.permissions || {});
    return data;
  };

  const register = async (formData) => {
    const { data } = await axiosClient.post('/auth/register/', formData);
    return data;
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem('refresh_token');
    try {
      if (refreshToken) {
        await axiosClient.post('/auth/logout/', { refresh: refreshToken });
      }
    } catch {

    } finally {
      clearAuthState();
    }
  };

  const hasPermission = useCallback(
    (moduleCode, actionCode) => {
      const modulePerms = permissions[moduleCode];
      if (!modulePerms) return false;
      return modulePerms.includes(actionCode);
    },
    [permissions]
  );

  const hasModuleAccess = useCallback(
    (moduleCode) => {
      const modulePerms = permissions[moduleCode];
      return Array.isArray(modulePerms) && modulePerms.length > 0;
    },
    [permissions]
  );

  const value = {
    user,
    roles,
    modules,
    permissions,
    loading,
    isAuthenticated: Boolean(user),
    login,
    register,
    logout,
    refreshUser: fetchMe,
    hasPermission,
    hasModuleAccess,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// Custom hook so any component can simpley call const { user, hasPermission } = useAuth()
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return context;
}