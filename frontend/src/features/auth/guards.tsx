import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './auth-context';
import { loginPathForPath, PORTAL_ROLES, postAuthTarget, type Portal } from './roles';

export function FullPageLoader({ label = 'Checking your session…' }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      className="flex min-h-screen items-center justify-center bg-canvas px-4 text-sm text-ink-700"
    >
      {label}
    </div>
  );
}

/** Requires an authenticated session; otherwise redirects to the matching sign-in page. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { status, user } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <FullPageLoader />;
  }
  if (status !== 'authenticated' || !user) {
    return (
      <Navigate
        to={loginPathForPath(location.pathname)}
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }
  if (user.must_change_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />;
  }
  return <>{children}</>;
}

/** Requires one of the roles allowed into a portal; wrong-role users are sent to /forbidden. */
export function RequirePortal({ portal, children }: { portal: Portal; children: ReactNode }) {
  const { user } = useAuth();
  const allowed = PORTAL_ROLES[portal];
  if (!user || !user.roles.some((role) => allowed.includes(role))) {
    return <Navigate to="/forbidden" replace />;
  }
  return <>{children}</>;
}

/** For login/register pages: authenticated visitors are forwarded to their portal. */
export function RedirectIfAuthenticated({ children }: { children: ReactNode }) {
  const { status, user } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <FullPageLoader />;
  }
  if (status === 'authenticated' && user) {
    return <Navigate to={postAuthTarget(user, location.state)} replace />;
  }
  return <>{children}</>;
}
