import { useEffect, useRef, type ReactNode } from 'react';
import { cn } from '../../lib/cn';

export interface ModalProps {
  open: boolean;
  title: string;
  description?: string;
  onClose: () => void;
  children?: ReactNode;
  footer?: ReactNode;
  /** Set for destructive confirmations: backdrop/Escape will not dismiss. */
  requireExplicitChoice?: boolean;
  className?: string;
}

export function Modal({
  open,
  title,
  description,
  onClose,
  children,
  footer,
  requireExplicitChoice = false,
  className,
}: ModalProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  // Keep the latest callback in a ref so parent re-renders (e.g. while typing in a field) do not
  // re-run this effect and steal focus back into the dialog on every keystroke.
  const onCloseRef = useRef(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    dialogRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !requireExplicitChoice) {
        onCloseRef.current();
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      previous?.focus?.();
    };
  }, [open, requireExplicitChoice]);

  if (!open) return null;

  const titleId = 'modal-title';
  const descriptionId = description ? 'modal-description' : undefined;

  return (
    <div
      className="fixed inset-0 z-40 flex items-center justify-center bg-ink-900/50 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !requireExplicitChoice) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descriptionId}
        tabIndex={-1}
        className={cn(
          'w-full rounded-xl border border-line bg-surface shadow-raised outline-none',
          className ?? 'max-w-lg',
        )}
      >
        <header className="border-b border-line px-5 py-4">
          <h2 id={titleId} className="text-base font-semibold text-ink-900">
            {title}
          </h2>
          {description && (
            <p id={descriptionId} className="mt-1 text-sm text-ink-700">
              {description}
            </p>
          )}
        </header>
        <div className="px-5 py-4 text-sm text-ink-900">{children}</div>
        {footer && (
          <footer className="flex flex-wrap justify-end gap-2 border-t border-line px-5 py-3">
            {footer}
          </footer>
        )}
      </div>
    </div>
  );
}
