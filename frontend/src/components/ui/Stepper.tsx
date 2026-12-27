import { cn } from '../../lib/cn';

export interface Step {
  key: string;
  label: string;
}

export interface StepperProps {
  steps: Step[];
  /** Zero-based index of the current step. */
  current: number;
  className?: string;
}

export function Stepper({ steps, current, className }: StepperProps) {
  return (
    <ol className={cn('flex flex-wrap items-center gap-2', className)} aria-label="Progress">
      {steps.map((step, index) => {
        const state = index < current ? 'complete' : index === current ? 'current' : 'upcoming';
        return (
          <li key={step.key} className="flex items-center gap-2" aria-current={state === 'current' ? 'step' : undefined}>
            <span
              className={cn(
                'flex h-7 w-7 items-center justify-center rounded-full border text-xs font-semibold',
                state === 'complete' && 'border-primary-700 bg-primary-700 text-white',
                state === 'current' && 'border-primary-700 bg-primary-50 text-primary-700',
                state === 'upcoming' && 'border-line bg-surface text-ink-400',
              )}
            >
              {index + 1}
            </span>
            <span
              className={cn(
                'text-sm',
                state === 'current' ? 'font-semibold text-ink-900' : 'text-ink-700',
              )}
            >
              {step.label}
            </span>
            {index < steps.length - 1 && <span aria-hidden="true" className="mx-1 h-px w-6 bg-line" />}
          </li>
        );
      })}
    </ol>
  );
}
