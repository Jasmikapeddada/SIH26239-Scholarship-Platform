import { useState, type FormEvent } from 'react';
import type { AdminScheme } from '../../../api/types';
import { Button, Callout, Input, Modal, Textarea } from '../../../components/ui';
import { createSchemeVersion } from '../api';
import { apiErrorMessage } from '../errors';
import { formatTimestamp, versionStatusLabel } from '../format';

const SELECT_CLASS =
  'h-10 w-full rounded-md border border-line bg-surface px-3 text-sm text-ink-900 focus:border-primary-600';

export interface CreateVersionModalProps {
  scheme: AdminScheme;
  onClose: () => void;
  onCreated: (versionId: string) => void;
}

/**
 * Creates a draft scheme version. Cloning copies metadata and all child rows from an existing
 * version of the same scheme; leaving the clone source empty starts from an empty draft.
 */
export function CreateVersionModal({ scheme, onClose, onCreated }: CreateVersionModalProps) {
  const formId = 'create-version-form';
  const [academicYear, setAcademicYear] = useState('');
  const [versionLabel, setVersionLabel] = useState('');
  const [cloneFrom, setCloneFrom] = useState(scheme.versions[0]?.id ?? '');
  const [effectiveFrom, setEffectiveFrom] = useState('');
  const [effectiveTo, setEffectiveTo] = useState('');
  const [guidelineTitle, setGuidelineTitle] = useState('');
  const [guidelineDate, setGuidelineDate] = useState('');
  const [sourceNotes, setSourceNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const year = academicYear.trim();
    const label = versionLabel.trim();
    if (!/^\d{4}-\d{2}$/.test(year)) {
      setError('Academic year must use the format YYYY-YY, for example 2026-27.');
      return;
    }
    if (!label) {
      setError('Version label is required.');
      return;
    }
    if (effectiveFrom && effectiveTo && effectiveFrom > effectiveTo) {
      setError('Effective from must not be after effective to.');
      return;
    }
    const payload: Record<string, unknown> = {
      academic_year: year,
      version_label: label,
    };
    if (cloneFrom) payload.clone_from_version_id = cloneFrom;
    if (effectiveFrom) payload.effective_from = effectiveFrom;
    if (effectiveTo) payload.effective_to = effectiveTo;
    if (guidelineTitle.trim()) payload.guideline_title = guidelineTitle.trim();
    if (guidelineDate) payload.guideline_date = guidelineDate;
    if (sourceNotes.trim()) payload.source_notes = sourceNotes.trim();

    setSaving(true);
    setError(null);
    try {
      const created = await createSchemeVersion(scheme.id, payload);
      onCreated(created.id);
    } catch (saveError) {
      setError(apiErrorMessage(saveError));
      setSaving(false);
    }
  }

  return (
    <Modal
      open
      title={`Create draft version — ${scheme.code}`}
      description="New versions always start as drafts. Draft configuration can be edited until it is activated."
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
            Create draft
          </Button>
        </>
      }
    >
      <form id={formId} onSubmit={(event) => void handleSubmit(event)} noValidate className="space-y-3">
        {error && (
          <Callout tone="danger" title="Could not create draft" className="mb-1">
            <p>{error}</p>
          </Callout>
        )}

        <label className="flex flex-col gap-1.5 text-sm font-medium text-ink-900">
          Clone from existing version
          <select value={cloneFrom} onChange={(event) => setCloneFrom(event.target.value)} className={SELECT_CLASS}>
            <option value="">Start from an empty draft</option>
            {scheme.versions.map((version) => (
              <option key={version.id} value={version.id}>
                {version.academic_year} · {version.version_label} ({versionStatusLabel(version.status)}) · created{' '}
                {formatTimestamp(version.created_at)}
              </option>
            ))}
          </select>
          <span className="text-xs font-normal text-ink-700">
            Cloning copies the version metadata and every rule, form field, document requirement,
            benefit component and workflow row. Schema-shaped references in rules are copied
            unchanged, so review version-specific dates and references before activation.
          </span>
        </label>

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Academic year"
            placeholder="2026-27"
            hint="Format YYYY-YY."
            value={academicYear}
            onChange={(event) => setAcademicYear(event.target.value)}
            required
          />
          <Input
            label="Version label"
            placeholder="v1"
            value={versionLabel}
            onChange={(event) => setVersionLabel(event.target.value)}
            required
          />
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Effective from (optional)"
            type="date"
            value={effectiveFrom}
            onChange={(event) => setEffectiveFrom(event.target.value)}
          />
          <Input
            label="Effective to (optional)"
            type="date"
            value={effectiveTo}
            onChange={(event) => setEffectiveTo(event.target.value)}
          />
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Guideline title (optional override)"
            value={guidelineTitle}
            onChange={(event) => setGuidelineTitle(event.target.value)}
          />
          <Input
            label="Guideline date (optional override)"
            type="date"
            value={guidelineDate}
            onChange={(event) => setGuidelineDate(event.target.value)}
          />
        </div>

        <Textarea
          label="Source notes (optional override)"
          value={sourceNotes}
          onChange={(event) => setSourceNotes(event.target.value)}
          rows={3}
        />
      </form>
    </Modal>
  );
}
