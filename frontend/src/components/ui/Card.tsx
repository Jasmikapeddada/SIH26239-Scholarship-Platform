import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '../../lib/cn';

export interface CardProps extends HTMLAttributes<HTMLElement> {
  title?: string;
  description?: string;
  footer?: ReactNode;
  as?: 'section' | 'article' | 'div';
}

export function Card({
  title,
  description,
  footer,
  as: Tag = 'section',
  className,
  children,
  ...rest
}: CardProps) {
  return (
    <Tag className={cn('rounded-xl border border-line bg-surface shadow-card', className)} {...rest}>
      {(title || description) && (
        <header className="border-b border-line px-5 py-4">
          {title && <h2 className="text-base font-semibold text-ink-900">{title}</h2>}
          {description && <p className="mt-1 text-sm text-ink-700">{description}</p>}
        </header>
      )}
      <div className="px-5 py-4">{children}</div>
      {footer && <footer className="border-t border-line px-5 py-3">{footer}</footer>}
    </Tag>
  );
}
