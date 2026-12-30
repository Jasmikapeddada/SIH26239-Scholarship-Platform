import { useId } from 'react';
import { cn } from '../../lib/cn';

export interface Option {
  value: string;
  label: string;
}

interface FieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string | null;
  error?: string;
  required?: boolean;
  disabled?: boolean;
}

function Mark() {
  return (
    <span className="ml-0.5 text-danger-600" aria-hidden="true">
      *
    </span>
  );
}

function Note({ id, hint, error }: { id: string; hint?: string | null; error?: string }) {
  if (error) {
    return (
      <p id={id} role="alert" className="text-xs font-medium text-danger-600">
        {error}
      </p>
    );
  }
  return hint ? (
    <p id={id} className="text-xs text-ink-700">
      {hint}
    </p>
  ) : null;
}

export function SelectField({
  label,
  value,
  onChange,
  options,
  hint,
  error,
  required,
  disabled,
}: FieldProps & { options: Option[] }) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium text-ink-900">
        {label}
        {required && <Mark />}
      </label>
      <select
        id={id}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={error ? true : undefined}
        aria-describedby={hint || error ? `${id}-note` : undefined}
        className="h-10 w-full rounded-md border border-line bg-surface px-3 text-sm text-ink-900 focus:border-primary-600 aria-[invalid=true]:border-danger-600"
      >
        <option value="">Choose…</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <Note id={`${id}-note`} hint={hint} error={error} />
    </div>
  );
}

const YES_NO: Option[] = [
  { value: 'yes', label: 'Yes' },
  { value: 'no', label: 'No' },
];

export function ChoiceField({
  label,
  value,
  onChange,
  options = YES_NO,
  hint,
  error,
  required,
  disabled,
}: FieldProps & { options?: Option[] }) {
  const id = useId();
  return (
    <fieldset
      disabled={disabled}
      aria-describedby={hint || error ? `${id}-note` : undefined}
      className="flex min-w-0 flex-col gap-1.5"
    >
      <legend className="mb-1.5 text-sm font-medium text-ink-900">
        {label}
        {required && <Mark />}
      </legend>
      <div className="flex flex-wrap gap-2">
        {options.map((option) => (
          <label
            key={option.value}
            className={cn(
              'flex min-h-10 cursor-pointer items-center gap-2 rounded-md border px-3 py-2 text-sm text-ink-900',
              value === option.value ? 'border-primary-600 bg-primary-50' : 'border-line bg-surface',
            )}
          >
            <input
              type="radio"
              name={id}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="accent-primary-700"
            />
            {option.label}
          </label>
        ))}
      </div>
      <Note id={`${id}-note`} hint={hint} error={error} />
    </fieldset>
  );
}
