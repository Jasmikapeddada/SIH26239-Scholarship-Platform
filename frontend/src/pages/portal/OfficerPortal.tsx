import { AppShell, type NavItem } from '../../components/layout/AppShell';
import { Callout, Card, EmptyState } from '../../components/ui';
import { useAuth } from '../../features/auth/auth-context';
import { PortalTopbar } from '../../features/auth/PortalTopbar';
import { roleLabel } from '../../features/auth/roles';

const NAV: NavItem[] = [{ key: 'dashboard', label: 'Dashboard', to: '/officer' }];

export function OfficerPortal() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <AppShell
      portalName="Officer Portal"
      navItems={NAV}
      activeKey="dashboard"
      topbar={<PortalTopbar />}
    >
      <div className="mx-auto max-w-4xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Officer portal</p>
        <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">
          Welcome, {user.full_name}
        </h1>
        {user.officer_profile?.designation && (
          <p className="mt-1 text-sm text-ink-700">Designation: {user.officer_profile.designation}</p>
        )}

        <Callout tone="prototype" title="Your officer portal is ready" className="mt-6">
          The scoped review queue, application workspace and AI-assisted findings arrive with the
          workflow phases. Every decision in this prototype is made by a human officer; AI findings are
          advisory only and payments are simulated.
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
          title="Your review queue is empty"
          description="Applications assigned to your role and scope will appear here once application intake and routing are enabled."
        />
      </div>
    </AppShell>
  );
}
