import { Link } from 'react-router-dom';
import { Callout, Card, EmptyState } from '../../components/ui';
import { useAuth } from '../../features/auth/auth-context';
import { roleLabel } from '../../features/auth/roles';
import { primaryLinkClass } from '../../lib/linkStyles';

/** Admin dashboard (`/admin`). Scheme configuration is available; other admin tools arrive later. */
export function AdminPortal() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <div className="mx-auto max-w-4xl">
      <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Admin portal</p>
      <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">
        Welcome, {user.full_name}
      </h1>

      <Callout tone="prototype" title="Your admin portal is ready" className="mt-6">
        Scheme catalogue and configuration are available: review scheme versions, clone a draft,
        edit its rules, form fields, document requirements, benefits and workflow, then activate or
        retire it with validation. User administration, institution management, integration
        settings and audit log screens arrive in later development phases. Seeded data is marked as
        proposed or research-pending; no invented scheme rules are shown.
      </Callout>

      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/admin/schemes" className={primaryLinkClass}>
          Manage scheme configuration
        </Link>
      </div>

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
        title="More administration tools arrive later"
        description="User management, institution registries, integration settings and audit log screens will appear here in later development phases."
      />
    </div>
  );
}
