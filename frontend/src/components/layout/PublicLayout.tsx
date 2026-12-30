import { Link, NavLink, Outlet } from 'react-router-dom';
import { cn } from '../../lib/cn';

export const PROTOTYPE_DISCLAIMER =
  'Academic prototype (SIH26239) · Not a Government portal · Synthetic data only · Simulated payments · AI findings are advisory; authorised officers decide.';

const NAV_LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/schemes', label: 'Schemes' },
  { to: '/login', label: 'Sign in' },
  { to: '/register', label: 'Register' },
];

export function PublicLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-paper-50">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <div className="bg-ink-900 px-4 py-2 text-center text-xs text-paper-50">
        Academic prototype — synthetic data only · AI outputs are advisory · payments are simulated · not a
        Government of India portal
      </div>
      <header className="border-b border-line bg-paper-50">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2 text-ink-900">
            <span
              aria-hidden="true"
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-700 text-sm font-bold text-white"
            >
              S
            </span>
            <span className="font-display text-lg font-semibold leading-tight">
              SIH26239 Scholarship Platform
            </span>
          </Link>
          <nav aria-label="Public navigation" className="flex items-center gap-1 sm:gap-3">
            {NAV_LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  cn(
                    'rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors sm:px-3',
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-ink-700 hover:bg-paper-100 hover:text-ink-900',
                  )
                }
              >
                {link.label}
              </NavLink>
            ))}
            <span className="ml-1 rounded-full border border-line bg-paper-100 px-3 py-1 text-xs font-medium text-ink-700">
              Prototype
            </span>
          </nav>
        </div>
      </header>
      <main id="main-content" className="flex-1">
        <Outlet />
      </main>
      <footer className="bg-navy-950 px-4 py-6 text-center text-xs text-paper-100/80">
        <p className="mx-auto max-w-4xl">{PROTOTYPE_DISCLAIMER}</p>
        <p className="mx-auto mt-2 max-w-4xl">
          SIH26239 — Ministry of Tribal Affairs problem statement · Final-year academic project
        </p>
      </footer>
    </div>
  );
}
