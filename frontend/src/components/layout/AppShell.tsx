import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { cn } from '../../lib/cn';

export interface NavItem {
  key: string;
  label: string;
  to: string;
}

export interface AppShellProps {
  portalName: string;
  navItems: NavItem[];
  activeKey?: string;
  topbar?: ReactNode;
  children: ReactNode;
}

/** Portal shell: sidebar + top bar + prototype footer, shared by student/officer/admin portals. */
export function AppShell({ portalName, navItems, activeKey, topbar, children }: AppShellProps) {
  return (
    <div className="flex min-h-screen bg-canvas">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <aside className="hidden w-60 shrink-0 flex-col border-r border-line bg-surface lg:flex">
        <div className="border-b border-line px-5 py-4">
          <p className="font-display text-base font-semibold text-ink-900">SIH26239</p>
          <p className="text-xs text-ink-700">{portalName}</p>
        </div>
        <nav aria-label={`${portalName} navigation`} className="flex flex-col gap-1 p-3">
          {navItems.map((item) => (
            <Link
              key={item.key}
              to={item.to}
              aria-current={item.key === activeKey ? 'page' : undefined}
              className={cn(
                'rounded-md px-3 py-2 text-sm',
                item.key === activeKey
                  ? 'bg-primary-50 font-semibold text-primary-700'
                  : 'text-ink-700 hover:bg-canvas',
              )}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-4 border-b border-line bg-surface px-4 py-3 sm:px-6">
          <span className="text-sm font-medium text-ink-700 lg:hidden">{portalName}</span>
          <div className="ml-auto flex items-center gap-3">{topbar}</div>
        </header>
        <main id="main-content" className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
        <footer className="border-t border-line px-4 py-3 text-xs text-ink-700 sm:px-6">
          Academic prototype · Synthetic data only · Payments simulated · AI findings are advisory.
        </footer>
      </div>
    </div>
  );
}
