import { Link } from 'react-router-dom';
import { Badge, Button } from '../../components/ui';
import { useAuth } from './auth-context';
import { roleLabel } from './roles';
import { useSignOut } from './useSignOut';

/** Signed-in identity, change-password link and sign-out control for portal shells. */
export function PortalTopbar() {
  const { user } = useAuth();
  const signOut = useSignOut();
  if (!user) return null;
  return (
    <div className="flex flex-wrap items-center justify-end gap-2 text-sm">
      <span className="hidden font-medium text-ink-900 sm:inline">{user.full_name}</span>
      {user.roles.map((role) => (
        <Badge key={role} tone="info">
          {roleLabel(role)}
        </Badge>
      ))}
      <Link
        to="/change-password"
        className="rounded-md px-2 py-1 font-medium text-primary-700 hover:bg-primary-50"
      >
        Change password
      </Link>
      <Button variant="secondary" size="sm" onClick={() => void signOut()}>
        Sign out
      </Button>
    </div>
  );
}
