import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

export interface AuthCardProps {
  title: string;
  description?: string;
  children: ReactNode;
  footer?: ReactNode;
}

/** Centered card used by sign-in, registration and password pages. */
export function AuthCard({ title, description, children, footer }: AuthCardProps) {
  return (
    <section className="mx-auto w-full max-w-md px-4 py-12 sm:px-6">
      <div className="rounded-xl border border-line bg-surface p-6 shadow-card sm:p-8">
        <h1 className="font-display text-2xl font-semibold text-ink-900">{title}</h1>
        {description && <p className="mt-2 text-sm leading-relaxed text-ink-700">{description}</p>}
        <div className="mt-6">{children}</div>
        {footer && <div className="mt-6 border-t border-line pt-4 text-sm text-ink-700">{footer}</div>}
      </div>
    </section>
  );
}

export function AuthBackLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="text-sm font-medium text-primary-700 underline underline-offset-2">
      {children}
    </Link>
  );
}
