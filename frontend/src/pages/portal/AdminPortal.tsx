import { AppShell, type NavItem } from '../../components/layout/AppShell';
import { Callout, Card, EmptyState } from '../../components/ui';
import { useAuth } from '../../features/auth/auth-context';
import { PortalTopbar } from '../../features/auth/PortalTopbar';
import { roleLabel } from '../../features/auth/roles';

const NAV: NavItem[] = [{ key: 'dashboard', label: 'Dashboard', to: '/admin' }];

export function AdminPortal() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <AppShell
      portalName="Admin Portal"
      navItems={NAV}
      activeKey="dashboard"
      topbar={<PortalTopbar />}
    >
      <div className="mx-auto max-w-4xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Admin portal</p>
        <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">
          Welcome, {user.full_name}
        </h1>

        <Callout tone="prototype" title="Your admin portal is ready" className="mt-6">
          User and officer administration, institution and assignment management, scheme configuration,
          integration settings and audit logs arrive in later development phases. Seeded reference data
          is marked as proposed or research-pending; no invented scheme rules are shown.
        </Callout>

        <Card title="Your account" className="mt-6">
          <dl className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-ink-700">Email</dt>
              <dd className="font-medium text-ink-900">{user.email}</dd>
            </div>
            <div>
              <dt className="text-ink-700">Roles</dt>
              <dd className="font-medium text-ink-900">
                {user.roles.map((role) => roleLabel(role)).join(', ')}
              </dd>
            </div>
            <div>
              <dt className="text-ink-700">Account status</dt>
              <dd className="font-medium capitalize text-ink-900">{user.status}</dd>
            </div>
            <div>
              <dt className="text-ink-700">Granted permissions</dt>
              <dd className="font-medium text-ink-900">{user.permissions.length}</dd>
            </div>
          </dl>
        </Card>

        <EmptyState
          className="mt-6"
          title="No administration data yet"
          description="Administration tables and editors will appear here once the scheme and institution phases are enabled."
        />
      </div>
    </AppShell>
  );
}
