import type { ReactNode } from 'react';
import { cn } from '../../lib/cn';

export interface EmptyStateProps {
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({ title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-line bg-surface px-6 py-10 text-center',
        className,
      )}
    >
      <p className="text-sm font-semibold text-ink-900">{title}</p>
      {description && <p className="max-w-md text-sm text-ink-700">{description}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}
