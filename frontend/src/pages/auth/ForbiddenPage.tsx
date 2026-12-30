import { Link, Navigate } from 'react-router-dom';
import { Button, Callout } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { useAuth } from '../../features/auth/auth-context';
import { FullPageLoader } from '../../features/auth/guards';
import { PORTAL_HOME, portalForRoles, roleLabel } from '../../features/auth/roles';
import { useSignOut } from '../../features/auth/useSignOut';
import { primaryLinkClass } from '../../lib/linkStyles';

export function ForbiddenPage() {
  const { status, user } = useAuth();
  const signOut = useSignOut();

  if (status === 'loading') {
    return <FullPageLoader />;
  }
  if (status !== 'authenticated' || !user) {
    return <Navigate to="/login" replace />;
  }

  const portal = portalForRoles(user.roles);
  const home = portal ? PORTAL_HOME[portal] : null;

  return (
    <AuthCard
      title="You do not have access to that page"
      description="Your account does not hold a role that is permitted to open the requested portal or page."
    >
      <Callout tone="info" title="Signed-in account">
        <p>{user.email}</p>
        <p className="mt-1">
          Roles: {user.roles.length > 0 ? user.roles.map(roleLabel).join(', ') : 'None assigned'}
        </p>
      </Callout>
      <div className="mt-5 flex flex-wrap items-center gap-3">
        {home && (
          <Link to={home} className={primaryLinkClass}>
            Go to your portal
          </Link>
        )}
        <Button variant="secondary" onClick={() => void signOut()}>
          Sign in with a different account
        </Button>
      </div>
    </AuthCard>
  );
}
