import { useState, type FormEvent } from 'react';
import type { AdminScheme, AdminSchemeVersion } from '../../../api/types';
import { Button, Callout, Input, Modal, Textarea } from '../../../components/ui';
import { updateAdminScheme, updateSchemeVersion } from '../api';
import { apiErrorMessage } from '../errors';
import { schemeStatusLabel } from '../format';

const SELECT_CLASS =
  'h-10 w-full rounded-md border border-line bg-surface px-3 text-sm text-ink-900 focus:border-primary-600';

export interface EditSchemeModalProps {
  scheme: AdminScheme;
  onClose: () => void;
  onSaved: () => Promise<void> | void;
}

/** Edits scheme catalogue metadata (all fields of `PATCH /admin/schemes/{id}`). */
export function EditSchemeModal({ scheme, onClose, onSaved }: EditSchemeModalProps) {
  const formId = 'edit-scheme-form';
  const [name, setName] = useState(scheme.name);
  const [shortName, setShortName] = useState(scheme.short_name);
  const [description, setDescription] = useState(scheme.description ?? '');
  const [status, setStatus] = useState(scheme.status);
  const [catalogueNote, setCatalogueNote] = useState(scheme.catalogue_note ?? '');
  const [guidelineTitle, setGuidelineTitle] = useState(scheme.guideline_title ?? '');
  const [guidelineDate, setGuidelineDate] = useState(scheme.guideline_date ?? '');
  const [displayOrder, setDisplayOrder] = useState(String(scheme.display_order));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const order = Number(displayOrder);
    if (!Number.isInteger(order) || order < 0) {
      setError('Display order must be a whole number of 0 or more.');
      return;
    }
    if (status === 'active' && !description.trim()) {
      setError('An active scheme requires a description.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await updateAdminScheme(scheme.id, {
        name: name.trim(),
        short_name: shortName.trim(),
        description: description.trim(),
        status,
        catalogue_note: catalogueNote.trim() ? catalogueNote.trim() : null,
        guideline_title: guidelineTitle.trim() ? guidelineTitle.trim() : null,
        guideline_date: guidelineDate || null,
        display_order: order,
      });
      await onSaved();
      onClose();
    } catch (saveError) {
      setError(apiErrorMessage(saveError));
      setSaving(false);
    }
  }

  return (
    <Modal
      open
      title={`Edit catalogue details — ${scheme.code}`}
      description="Catalogue details describe the scheme itself; versioned rules live on each scheme version."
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
            Save catalogue details
          </Button>
        </>
      }
    >
      <form id={formId} onSubmit={(event) => void handleSubmit(event)} noValidate className="space-y-3">
        {error && (
          <Callout tone="danger" title="Could not save" className="mb-1">
            <p>{error}</p>
          </Callout>
        )}
        <Input label="Scheme name" value={name} onChange={(event) => setName(event.target.value)} required />
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Short name"
            value={shortName}
            onChange={(event) => setShortName(event.target.value)}
            required
          />
          <label className="flex flex-col gap-1.5 text-sm font-medium text-ink-900">
            Catalogue status
            <select value={status} onChange={(event) => setStatus(event.target.value)} className={SELECT_CLASS}>
              {['active', 'research_pending', 'inactive'].map((value) => (
                <option key={value} value={value}>
                  {schemeStatusLabel(value)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <Textarea
          label="Description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          rows={3}
        />
        <Textarea
          label="Catalogue note"
          hint="Shown publicly for research-pending or inactive entries."
          value={catalogueNote}
          onChange={(event) => setCatalogueNote(event.target.value)}
          rows={2}
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Guideline title (catalogue reference)"
            value={guidelineTitle}
            onChange={(event) => setGuidelineTitle(event.target.value)}
          />
          <Input
            label="Guideline date (catalogue reference)"
            type="date"
            value={guidelineDate}
            onChange={(event) => setGuidelineDate(event.target.value)}
          />
        </div>
        <Input
          label="Display order"
          type="number"
          min={0}
          value={displayOrder}
          onChange={(event) => setDisplayOrder(event.target.value)}
        />
      </form>
    </Modal>
  );
}

export interface EditVersionModalProps {
  version: AdminSchemeVersion;
  onClose: () => void;
  onSaved: () => Promise<void> | void;
}

/** Edits metadata of a draft version (`PATCH /admin/scheme-versions/{id}`). */
export function EditVersionModal({ version, onClose, onSaved }: EditVersionModalProps) {
  const formId = 'edit-version-form';
  const [guidelineTitle, setGuidelineTitle] = useState(version.guideline_title ?? '');
  const [guidelineDate, setGuidelineDate] = useState(version.guideline_date ?? '');
  const [guidelineUrl, setGuidelineUrl] = useState(version.guideline_url ?? '');
  const [sourceNotes, setSourceNotes] = useState(version.source_notes ?? '');
  const [effectiveFrom, setEffectiveFrom] = useState(version.effective_from ?? '');
  const [effectiveTo, setEffectiveTo] = useState(version.effective_to ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await updateSchemeVersion(version.id, {
        guideline_title: guidelineTitle.trim() ? guidelineTitle.trim() : null,
        guideline_date: guidelineDate || null,
        guideline_url: guidelineUrl.trim() ? guidelineUrl.trim() : null,
        source_notes: sourceNotes.trim() ? sourceNotes.trim() : null,
        effective_from: effectiveFrom || null,
        effective_to: effectiveTo || null,
      });
      await onSaved();
      onClose();
    } catch (saveError) {
      setError(apiErrorMessage(saveError));
      setSaving(false);
    }
  }

  return (
    <Modal
      open
      title={`Edit draft version — ${version.academic_year} · ${version.version_label}`}
      description="Guideline references and notes are saved on this draft version only."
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
            Save version details
          </Button>
        </>
      }
    >
      <form id={formId} onSubmit={(event) => void handleSubmit(event)} noValidate className="space-y-3">
        {error && (
          <Callout tone="danger" title="Could not save" className="mb-1">
            <p>{error}</p>
          </Callout>
        )}
        <Input
          label="Guideline title"
          value={guidelineTitle}
          onChange={(event) => setGuidelineTitle(event.target.value)}
        />
        <Input
          label="Guideline date"
          type="date"
          value={guidelineDate}
          onChange={(event) => setGuidelineDate(event.target.value)}
        />
        <Input
          label="Guideline URL"
          type="url"
          placeholder="https://…"
          value={guidelineUrl}
          onChange={(event) => setGuidelineUrl(event.target.value)}
        />
        <Textarea
          label="Source notes"
          hint="Provenance and open-question notes for administrators; shown on scheme detail pages."
          value={sourceNotes}
          onChange={(event) => setSourceNotes(event.target.value)}
          rows={4}
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Effective from"
            type="date"
            value={effectiveFrom}
            onChange={(event) => setEffectiveFrom(event.target.value)}
          />
          <Input
            label="Effective to"
            type="date"
            value={effectiveTo}
            onChange={(event) => setEffectiveTo(event.target.value)}
          />
        </div>
      </form>
    </Modal>
  );
}
