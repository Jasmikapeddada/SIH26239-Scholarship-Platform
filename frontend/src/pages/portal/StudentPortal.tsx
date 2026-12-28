import { AppShell, type NavItem } from '../../components/layout/AppShell';
import { Callout, Card, EmptyState } from '../../components/ui';
import { useAuth } from '../../features/auth/auth-context';
import { PortalTopbar } from '../../features/auth/PortalTopbar';
import { roleLabel } from '../../features/auth/roles';

const NAV: NavItem[] = [{ key: 'dashboard', label: 'Dashboard', to: '/student' }];

export function StudentPortal() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <AppShell
      portalName="Student Portal"
      navItems={NAV}
      activeKey="dashboard"
      topbar={<PortalTopbar />}
    >
      <div className="mx-auto max-w-4xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Student portal</p>
        <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">
          Welcome, {user.full_name}
        </h1>
        {user.student_profile && (
          <p className="mt-1 text-sm text-ink-700">
            Student reference:{' '}
            <span className="font-mono text-ink-900">{user.student_profile.student_code}</span>
          </p>
        )}

        <Callout tone="prototype" title="Your student portal is ready" className="mt-6">
          Registration, sign-in and role-based access are working. The scheme catalogue, eligibility
          pre-check, application wizard, document upload and notifications arrive in later development
          phases. This is an academic prototype: no real scheme data or payments are used.
        </Callout>

        <Card title="Your account" className="mt-6">
          <dl className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-ink-700">Email</dt>
              <dd className="font-medium text-ink-900">{user.email}</dd>
            </div>
            <div>
              <dt className="text-ink-700">Account status</dt>
              <dd className="font-medium capitalize text-ink-900">{user.status}</dd>
            </div>
            <div>
              <dt className="text-ink-700">Roles</dt>
              <dd className="font-medium text-ink-900">
                {user.roles.map((role) => roleLabel(role)).join(', ')}
              </dd>
            </div>
            <div>
              <dt className="text-ink-700">Password change required</dt>
              <dd className="font-medium text-ink-900">{user.must_change_password ? 'Yes' : 'No'}</dd>
            </div>
          </dl>
        </Card>

        <EmptyState
          className="mt-6"
          title="No applications yet"
          description="Your applications and their status cards will appear here once the scheme catalogue and application phases are enabled."
        />
      </div>
    </AppShell>
  );
}
