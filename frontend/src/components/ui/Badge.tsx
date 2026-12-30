import type { ReactNode } from 'react';
import { cn } from '../../lib/cn';

export type BadgeTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'simulated';

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-canvas text-ink-700 border-line',
  info: 'bg-info-50 text-info-600 border-info-200',
  success: 'bg-success-50 text-success-700 border-success-200',
  warning: 'bg-amber-50 text-amber-600 border-amber-200',
  danger: 'bg-danger-50 text-danger-600 border-danger-200',
  simulated: 'bg-ink-900 text-paper-50 border-ink-900',
};

export interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
  /** Short textual prefix so status is never conveyed by colour alone. */
  srLabel?: string;
}

export function Badge({ tone = 'neutral', children, className, srLabel }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium',
        TONES[tone],
        className,
      )}
    >
      {srLabel && <span className="sr-only">{srLabel}: </span>}
      {children}
    </span>
  );
}

/** Simulated-payment marker required anywhere payment data is displayed (docs/design/08-ui-ux-design.md). */
export function SimulatedBadge() {
  return <Badge tone="simulated">SIMULATED — no real money is transferred</Badge>;
}
