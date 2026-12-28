import { useNavigate } from 'react-router-dom';
import { useAuth } from './auth-context';

/** Sign out from any authenticated page and return to the role selection page. */
export function useSignOut(): () => Promise<void> {
  const { logout } = useAuth();
  const navigate = useNavigate();
  return async () => {
    await logout();
    navigate('/login', { replace: true });
  };
}
