import type { ReactNode } from 'react';
import { cn } from '../../lib/cn';

export type CalloutTone = 'info' | 'warning' | 'danger' | 'prototype';

const TONES: Record<CalloutTone, string> = {
  info: 'border-info-200 bg-info-50 text-ink-900',
  warning: 'border-amber-200 bg-amber-50 text-ink-900',
  danger: 'border-danger-200 bg-danger-50 text-ink-900',
  prototype: 'border-primary-600/25 bg-primary-50 text-ink-900',
};

export interface CalloutProps {
  tone?: CalloutTone;
  title?: string;
  children: ReactNode;
  className?: string;
}

export function Callout({ tone = 'info', title, children, className }: CalloutProps) {
  return (
    <div
      role={tone === 'danger' ? 'alert' : 'note'}
      className={cn('rounded-md border px-4 py-3 text-sm', TONES[tone], className)}
    >
      {title && <p className="font-semibold">{title}</p>}
      <div className={cn(title && 'mt-1', 'text-ink-700')}>{children}</div>
    </div>
  );
}
