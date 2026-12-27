import { Callout, Card } from '../components/ui';
import { SystemStatus } from '../features/system/SystemStatus';

const FOUNDATIONS = [
  {
    title: 'Backend API foundation',
    body: 'FastAPI application factory with versioned routing (/api/v1), consistent error envelope, request IDs, structured logging, CORS allow-list, security headers and a database/storage readiness probe.',
  },
  {
    title: 'Frontend foundation',
    body: 'React + TypeScript + Vite + Tailwind with the original paper/ink/indigo design tokens, accessible base components and a typed API client.',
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
            Academic prototype · Phase 2 foundation
          </p>
          <h1 className="mt-3 font-display text-4xl font-semibold leading-tight text-ink-900 sm:text-5xl">
            Scholarship management, made clear.
          </h1>
          <p className="mt-4 text-base leading-relaxed text-ink-700 sm:text-lg">
            One guided workflow for Ministry of Tribal Affairs scholarship schemes — from application
            to simulated payment tracking. Human officers make every decision; AI only prepares
            advisory findings.
          </p>
        </div>

        <Callout tone="prototype" title="Development foundation only" className="mt-8 max-w-3xl">
          Accounts, the scheme catalogue, applications, document upload and AI-assisted review are
          delivered in later phases. No application data is accepted yet, and the catalogue is not
          populated with scheme rules until they are verified and seeded.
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
