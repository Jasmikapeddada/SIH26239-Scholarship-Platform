import { useState } from 'react';
import { Button, Input, type InputProps } from '../../components/ui';

export type PasswordFieldProps = Omit<InputProps, 'type'>;

/** Password input with an accessible show/hide toggle. */
export function PasswordField({ label, ...rest }: PasswordFieldProps) {
  const [visible, setVisible] = useState(false);
  const lowerLabel = label.toLowerCase();
  return (
    <div className="flex items-start gap-2">
      <div className="min-w-0 flex-1">
        <Input {...rest} label={label} type={visible ? 'text' : 'password'} />
      </div>
      <Button
        variant="secondary"
        size="md"
        type="button"
        className="shrink-0"
        aria-label={visible ? `Hide ${lowerLabel}` : `Show ${lowerLabel}`}
        aria-pressed={visible}
        onClick={() => setVisible((current) => !current)}
      >
        {visible ? 'Hide' : 'Show'}
      </Button>
    </div>
  );
}
