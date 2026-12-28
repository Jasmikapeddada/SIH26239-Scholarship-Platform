import { Link } from 'react-router-dom';
import { Callout, Card } from '../../components/ui';
import { primaryLinkClass, textLinkClass } from '../../lib/linkStyles';

export function LoginRolePage() {
  return (
    <section className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Sign in</p>
        <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">Choose your portal</h1>
        <p className="mt-3 text-sm leading-relaxed text-ink-700">
          Accounts and role-based portals are active in this prototype. After signing in, your account
          roles decide which portal you see.
        </p>
      </div>

      <div className="mt-8 grid gap-4 md:grid-cols-2">
        <Card
          as="article"
          title="Student"
          description="For students applying under the scholarship schemes."
        >
          <p className="text-sm leading-relaxed text-ink-700">
            Register with fictional details, sign in and open your student portal.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Link to="/login/student" className={primaryLinkClass}>
              Student sign in
            </Link>
            <Link to="/register" className={textLinkClass + ' text-sm'}>
              Create a student account
            </Link>
          </div>
        </Card>

        <Card
          as="article"
          title="Officer"
          description="For institution, district, state, ministry and selection committee officers."
        >
          <p className="text-sm leading-relaxed text-ink-700">
            Review applications assigned to your scope. Officer accounts are created by an administrator.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Link to="/login/officer" className={primaryLinkClass}>
              Officer sign in
            </Link>
          </div>
        </Card>
      </div>

      <Callout tone="prototype" className="mt-6">
        <p>
          Administrator?{' '}
          <Link to="/login/officer" className={textLinkClass}>
            Use the officer sign-in form
          </Link>{' '}
          — administrator accounts are detected from the account and land in the admin portal.
        </p>
        <p className="mt-2">
          This is an academic prototype. Use fictional credentials only; never enter real government,
          bank or identity credentials.
        </p>
      </Callout>
    </section>
  );
}
