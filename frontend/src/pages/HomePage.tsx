import { Link } from 'react-router-dom';
import { Callout, Card } from '../components/ui';
import { SystemStatus } from '../features/system/SystemStatus';
import { primaryLinkClass, secondaryLinkClass } from '../lib/linkStyles';

const FOUNDATIONS = [
  {
    title: 'Role-based accounts',
    body: 'Students can register and sign in; seeded officers and administrators use separate role-aware portals. Access is enforced by the backend and refreshed tokens stay in memory only.',
  },
  {
    title: 'Accessible portal foundation',
    body: 'React + TypeScript + Vite + Tailwind with the paper/ink/indigo design tokens, accessible base components, keyboard-friendly forms and clear loading, empty and error states.',
  },
  {
    title: 'Data and AI policy',
    body: 'Synthetic or fictional data only. AI findings are advisory and never decide applications. Payments are simulated; no live government, bank or identity integration is used.',
  },
];

export function HomePage() {
  return (
    <>
      <section className="mx-auto max-w-6xl px-4 pb-10 pt-12 sm:px-6">
        <div className="max-w-3xl">
          <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">
            Academic prototype · Phase 3 accounts enabled
          </p>
          <h1 className="mt-3 font-display text-4xl font-semibold leading-tight text-ink-900 sm:text-5xl">
            Scholarship management, made clear.
          </h1>
          <p className="mt-4 text-base leading-relaxed text-ink-700 sm:text-lg">
            One guided workflow for Ministry of Tribal Affairs scholarship schemes — from application
            to simulated payment tracking. Human officers make every decision; AI only prepares
            advisory findings.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Link to="/login/student" className={primaryLinkClass}>
              Student sign in
            </Link>
            <Link to="/register" className={secondaryLinkClass}>
              Create student account
            </Link>
            <Link to="/login/officer" className={secondaryLinkClass}>
              Officer sign in
            </Link>
          </div>
        </div>

        <Callout tone="prototype" title="Phase 3: accounts and role-based portals" className="mt-8 max-w-3xl">
          Registration, sign-in and role-aware portals are available now. The scheme catalogue,
          eligibility pre-check, applications, document upload and AI-assisted review arrive in later
          phases, and the catalogue is not populated with scheme rules until they are verified and
          seeded. Use fictional details only.
        </Callout>

        <div className="mt-10 grid gap-4 md:grid-cols-3">
          {FOUNDATIONS.map((item) => (
            <Card key={item.title} title={item.title} as="article">
              <p className="text-sm leading-relaxed text-ink-700">{item.body}</p>
            </Card>
          ))}
        </div>

        <Card title="Platform status" description="Live readiness probe from GET /api/v1/health." className="mt-6">
          <SystemStatus />
        </Card>
      </section>
    </>
  );
}
