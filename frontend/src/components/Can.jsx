import { useAuth } from '../context/AuthContext';

export default function Can({ module, action, children }) {
  const { hasPermission } = useAuth();
  if (!hasPermission(module, action)) return null;
  return children;
}