import { useEffect, useRef, useState } from 'react';
import { Badge, Button, Callout, Modal, type BadgeTone } from '../../components/ui';
import { apiErrorInfo } from '../schemes/errors';
import { formatTimestamp } from '../schemes/format';
import {
  deleteDocument,
  openDocument,
  uploadDocument,
  type ApplicationDetail,
  type DocumentFile,
  type DocumentSlot,
} from './api';

function fileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formats(slot: DocumentSlot): string {
  return [...new Set(slot.accepted_formats.map((item) => item.toUpperCase().replace('JPEG', 'JPG')))].join(', ');
}

function slotBadge(slot: DocumentSlot): { label: string; tone: BadgeTone } {
  if (slot.needed === 'no') return { label: 'Not needed now', tone: 'neutral' };
  if (slot.file) return { label: 'Uploaded', tone: 'success' };
  if (slot.needed === 'yes') return { label: 'Needed', tone: 'warning' };
  if (slot.needed === 'maybe') return { label: 'May be needed', tone: 'info' };
  return { label: 'Optional', tone: 'neutral' };
}

interface DocumentSlotsProps {
  app: ApplicationDetail;
  /** Present while the student can still change the documents. */
  onChange?: (app: ApplicationDetail) => void;
}

/** Every document of the application, with upload, view, replace and remove. */
export function DocumentSlots({ app, onChange }: DocumentSlotsProps) {
  const [busySlot, setBusySlot] = useState<string | null>(null);
  const [problem, setProblem] = useState<{ slot: string; text: string } | null>(null);
  const [notice, setNotice] = useState('');
  const [viewing, setViewing] = useState<DocumentFile | null>(null);
  const [removing, setRemoving] = useState<DocumentSlot | null>(null);

  const run = async (slot: DocumentSlot, done: string, action: () => Promise<ApplicationDetail>) => {
    setBusySlot(slot.slot_key);
    setProblem(null);
    setNotice('');
    try {
      onChange?.(await action());
      setNotice(`${slot.label}: ${done}`);
    } catch (caught) {
      const { message, details } = apiErrorInfo(caught);
      setProblem({ slot: slot.slot_key, text: details[0]?.issue ?? message });
    } finally {
      setBusySlot(null);
    }
  };

  const upload = (slot: DocumentSlot, file: File) => {
    if (file.size > slot.max_size_mb * 1024 * 1024) {
      setProblem({ slot: slot.slot_key, text: `This file is larger than ${slot.max_size_mb} MB.` });
      return;
    }
    void run(slot, 'uploaded.', () => uploadDocument(app.id, slot.slot_key, file));
  };

  const shown = app.documents.filter((slot) => slot.needed !== 'no' || slot.file);
  return (
    <div>
      <p role="status" className="sr-only">
        {notice}
      </p>
      <ul className="divide-y divide-line rounded-xl border border-line bg-surface">
        {shown.map((slot) => (
          <li key={slot.slot_key} className="px-4 py-4 text-sm" aria-label={slot.label}>
            <SlotRow
              slot={slot}
              editable={Boolean(onChange)}
              busy={busySlot === slot.slot_key}
              disabled={busySlot !== null}
              problem={problem?.slot === slot.slot_key ? problem.text : null}
              onFile={(file) => upload(slot, file)}
              onView={setViewing}
              onRemove={() => setRemoving(slot)}
            />
          </li>
        ))}
      </ul>
      {viewing && <DocumentViewer file={viewing} onClose={() => setViewing(null)} />}
      <Modal
        open={removing !== null}
        title="Remove this document?"
        description={removing ? `${removing.label}: the file and its earlier versions will be deleted.` : undefined}
        onClose={() => setRemoving(null)}
        requireExplicitChoice
        footer={
          <>
            <Button variant="secondary" onClick={() => setRemoving(null)}>
              Keep document
            </Button>
            <Button
              variant="danger"
              onClick={() => {
                const slot = removing;
                setRemoving(null);
                if (slot?.file) {
                  const { id } = slot.file;
                  void run(slot, 'removed.', () => deleteDocument(id));
                }
              }}
            >
              Remove
            </Button>
          </>
        }
      />
    </div>
  );
}

interface SlotRowProps {
  slot: DocumentSlot;
  editable: boolean;
  busy: boolean;
  disabled: boolean;
  problem: string | null;
  onFile: (file: File) => void;
  onView: (file: DocumentFile) => void;
  onRemove: () => void;
}

function SlotRow({ slot, editable, busy, disabled, problem, onFile, onView, onRemove }: SlotRowProps) {
  const input = useRef<HTMLInputElement>(null);
  const badge = slotBadge(slot);
  const { file } = slot;
  const canUpload = editable && slot.needed !== 'no';
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium text-ink-900">{slot.label}</span>
        <Badge tone={badge.tone}>{badge.label}</Badge>
      </div>
      {slot.description && <p className="mt-1 text-ink-700">{slot.description}</p>}
      {canUpload && slot.is_identity && (
        <p className="mt-1 font-medium text-ink-900">
          Never upload a real Aadhaar card. Use a made-up one with the first 8 digits hidden.
        </p>
      )}
      {file ? (
        <div className="mt-2 text-ink-700">
          <p className="break-all font-medium text-ink-900">{file.filename}</p>
          <p className="text-xs">
            {fileSize(file.size_bytes)} · {formatTimestamp(file.uploaded_at)}
            {file.version_no > 1 && ` · version ${file.version_no}`}
          </p>
          {file.carried_forward && <p className="mt-1">Copied from your approved earlier application.</p>}
          {slot.needed === 'no' && (
            <p className="mt-1">Your answers no longer need this document, so it is not sent with your application.</p>
          )}
          {slot.same_file_as.length > 0 && (
            <p className="mt-1 text-amber-600">
              The same file is also uploaded for: {slot.same_file_as.join(', ')}. Check that this is correct.
            </p>
          )}
        </div>
      ) : (
        !editable && <p className="mt-2 text-ink-700">No file was given.</p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {file && (
          <Button variant="secondary" size="sm" aria-label={`View ${slot.label}`} onClick={() => onView(file)}>
            View
          </Button>
        )}
        {canUpload && (
          <>
            <input
              ref={input}
              type="file"
              className="sr-only"
              tabIndex={-1}
              aria-label={`File for ${slot.label}`}
              accept={slot.accepted_formats.map((item) => `.${item}`).join(',')}
              onChange={(event) => {
                const chosen = event.target.files?.[0];
                event.target.value = '';
                if (chosen) onFile(chosen);
              }}
            />
            <Button
              variant={file ? 'secondary' : 'primary'}
              size="sm"
              loading={busy}
              disabled={disabled}
              aria-label={`${file ? 'Replace' : 'Upload'} ${slot.label}`}
              onClick={() => input.current?.click()}
            >
              {file ? 'Replace' : 'Choose file'}
            </Button>
          </>
        )}
        {editable && file && (
          <Button variant="ghost" size="sm" disabled={disabled} aria-label={`Remove ${slot.label}`} onClick={onRemove}>
            Remove
          </Button>
        )}
        {canUpload && (
          <span className="text-xs text-ink-700">
            {formats(slot)}, up to {slot.max_size_mb} MB
          </span>
        )}
      </div>
      {problem && (
        <p role="alert" className="mt-2 font-medium text-danger-600">
          {problem}
        </p>
      )}
      {slot.earlier_files.length > 0 && (
        <details className="mt-3">
          <summary className="cursor-pointer text-ink-700">Earlier versions ({slot.earlier_files.length})</summary>
          <ul className="mt-2 space-y-2">
            {slot.earlier_files.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center justify-between gap-2">
                <span className="break-all text-ink-700">
                  Version {item.version_no}: {item.filename}
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={`View version ${item.version_no} of ${slot.label}`}
                  onClick={() => onView(item)}
                >
                  View
                </Button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

function DocumentViewer({ file, onClose }: { file: DocumentFile; onClose: () => void }) {
  const [url, setUrl] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let created: string | null = null;
    openDocument(file.id)
      .then((blob) => {
        if (!active) return;
        created = URL.createObjectURL(new Blob([blob], { type: file.mime_type }));
        setUrl(created);
      })
      .catch((caught: unknown) => active && setProblem(apiErrorInfo(caught).message));
    return () => {
      active = false;
      if (created) URL.revokeObjectURL(created);
    };
  }, [file]);

  return (
    <Modal
      open
      title={file.filename}
      onClose={onClose}
      className="max-w-3xl"
      footer={
        <>
          {url && (
            <a
              href={url}
              download={file.filename}
              className="inline-flex min-h-10 items-center px-3 text-sm font-semibold text-primary-700 underline"
            >
              Download
            </a>
          )}
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        </>
      }
    >
      {problem && <Callout tone="danger">{problem}</Callout>}
      {!url && !problem && <p role="status">Opening document…</p>}
      {url &&
        (file.mime_type.startsWith('image/') ? (
          <img src={url} alt={`Uploaded file ${file.filename}`} className="mx-auto max-h-[65vh] object-contain" />
        ) : (
          <>
            <iframe src={url} title={file.filename} className="h-[60vh] w-full rounded-lg border border-line" />
            <p className="mt-2 text-xs text-ink-700">If the page stays blank on your phone, use Download.</p>
          </>
        ))}
    </Modal>
  );
}
