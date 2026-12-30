import { useEffect, useState, type FormEvent } from 'react';
import { Button, Callout, Modal, Textarea } from '../../components/ui';
import { apiErrorMessage } from './errors';

export interface JsonEditModalProps {
  title: string;
  description?: string;
  initialValue: unknown;
  submitLabel?: string;
  onClose: () => void;
  onSave: (value: unknown) => Promise<void>;
}

/**
 * Draft-only configuration rows are edited as schema-shaped JSON so every field stays available
 * without hand-building a form per row type. The server validates the payload identically to the
 * seed loader and any validation details are shown inline.
 */
export function JsonEditModal({
  title,
  description,
  initialValue,
  submitLabel = 'Save',
  onClose,
  onSave,
}: JsonEditModalProps) {
  const formId = 'json-edit-form';
  const [text, setText] = useState(() => JSON.stringify(initialValue, null, 2));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setText(JSON.stringify(initialValue, null, 2));
    setError(null);
  }, [initialValue]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    let parsed: unknown;
    try {
      parsed = JSON.parse(text);
    } catch {
      setError('Enter valid JSON before saving.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await onSave(parsed);
      setSaving(false);
      onClose();
    } catch (saveError) {
      setError(apiErrorMessage(saveError));
      setSaving(false);
    }
  }

  return (
    <Modal
      open
      title={title}
      description={description}
      onClose={() => {
        if (!saving) onClose();
      }}
      className="max-w-2xl"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={formId} loading={saving}>
            {submitLabel}
          </Button>
        </>
      }
    >
      <form id={formId} onSubmit={(event) => void handleSubmit(event)} noValidate>
        {error && (
          <Callout tone="danger" title="Could not save" className="mb-3">
            <p>{error}</p>
          </Callout>
        )}
        <Textarea
          label="JSON payload"
          hint="Fields follow the admin configuration schema. Server-side validation runs before saving."
          value={text}
          onChange={(event) => setText(event.target.value)}
          spellCheck={false}
          rows={18}
          className="min-h-72 font-mono text-xs leading-relaxed"
        />
      </form>
    </Modal>
  );
}
