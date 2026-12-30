import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import type { FormFieldRow } from '../../api/types';
import { Button, Callout, Card, Input, Modal, Stepper, Textarea } from '../../components/ui';
import {
  deleteApplication,
  getApplication,
  listInstitutions,
  saveApplication,
  submitApplication,
  withdrawApplication,
  type Answers,
  type ApplicationDetail,
  type InstitutionRef,
} from '../../features/applications/api';
import { ChoiceField, SelectField } from '../../features/applications/fields';
import {
  answerText,
  isVisible,
  sectionLabel,
  statusInfo,
  typeLabel,
} from '../../features/applications/format';
import { DocumentSlots } from '../../features/applications/documents';
import { PageState } from '../../features/applications/PageState';
import {
  BenefitPanel,
  EligibilityPanel,
  StatusBadge,
  Timeline,
} from '../../features/applications/panels';
import { useLoad } from '../../features/applications/useLoad';
import { EMPTY_FORM_ERRORS, formErrorsFrom } from '../../features/auth/formErrors';
import { apiErrorInfo } from '../../features/schemes/errors';
import { textLinkClass } from '../../lib/linkStyles';

const STEPS = [
  { key: 'form', label: 'Your answers' },
  { key: 'eligibility', label: 'Eligibility' },
  { key: 'documents', label: 'Documents' },
  { key: 'review', label: 'Review and submit' },
];

/** One application: a guided form while it is a draft, a read-only record afterwards. */
export function StudentApplicationPage() {
  const { id = '' } = useParams<{ id: string }>();
  const load = useCallback(() => getApplication(id), [id]);
  const { data, setData, error, reload } = useLoad(load);

  return (
    <div className="mx-auto max-w-4xl">
      <Link to="/student/applications" className={textLinkClass}>
        ← My applications
      </Link>
      {(!data || data.id !== id) && <PageState error={error} onRetry={reload} />}
      {data && data.id === id && (
        <>
          <header className="mt-4">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="font-display text-3xl font-semibold text-ink-900">
                {data.scheme.short_name}
              </h1>
              <StatusBadge status={data.status} />
            </div>
            <p className="mt-1 text-sm text-ink-700">
              {typeLabel(data.application_type)} · {data.academic_year}
              {data.application_no && (
                <>
                  {' · '}
                  <span className="font-mono text-ink-900">{data.application_no}</span>
                </>
              )}
            </p>
          </header>
          {data.can_edit ? (
            <DraftEditor
              key={`${data.id}:${data.version_label}`}
              app={data}
              onChange={setData}
              onReload={reload}
            />
          ) : (
            <SubmittedView app={data} onChange={setData} />
          )}
          <p className="mt-8 text-xs text-ink-700">{data.disclaimer}</p>
        </>
      )}
    </div>
  );
}

interface EditorProps {
  app: ApplicationDetail;
  onChange: (app: ApplicationDetail) => void;
  onReload: () => void;
}

function DraftEditor({ app, onChange, onReload }: EditorProps) {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Answers>(app.form_data);
  const [institution, setInstitution] = useState(app.institution?.id ?? '');
  const [reference, setReference] = useState(app.prior_award_reference ?? '');
  const [dirty, setDirty] = useState(false);
  const [savedAt, setSavedAt] = useState(false);
  const [busy, setBusy] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [errors, setErrors] = useState(EMPTY_FORM_ERRORS);
  const [stale, setStale] = useState(false);
  const loadInstitutions = useCallback(
    () => listInstitutions(app.scheme.code, app.academic_year),
    [app.scheme.code, app.academic_year],
  );
  const institutions = useLoad(loadInstitutions);

  // After a save or a reload the server's copy is the truth (it also drops hidden answers).
  useEffect(() => {
    setAnswers(app.form_data);
    setInstitution(app.institution?.id ?? '');
    setReference(app.prior_award_reference ?? '');
    setDirty(false);
    setStale(false);
    setErrors(EMPTY_FORM_ERRORS);
  }, [app]);

  useEffect(() => {
    if (!dirty) return undefined;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  const change = (update: () => void) => {
    update();
    setDirty(true);
    setSavedAt(false);
  };

  const attempt = async (action: () => Promise<void>) => {
    setBusy(true);
    setErrors(EMPTY_FORM_ERRORS);
    try {
      await action();
      return true;
    } catch (caught) {
      const { code } = apiErrorInfo(caught);
      setErrors(formErrorsFrom(caught));
      setStale(code === 'STALE_VERSION' || code === 'SCHEME_UPDATED');
      return false;
    } finally {
      setBusy(false);
    }
  };

  const save = () =>
    attempt(async () => {
      const saved = await saveApplication(app.id, {
        row_version: app.row_version,
        form_data: answers,
        institution_id: institution || null,
        ...(app.application_type === 'renewal'
          ? { prior_award_reference: reference.trim() || null }
          : {}),
      });
      onChange(saved);
      setSavedAt(true);
    });

  const goTo = async (next: number) => {
    // Later steps are calculated by the server, so unsaved answers are saved first.
    if (dirty && !(await save())) return;
    setStep(next);
    window.scrollTo?.({ top: 0 });
  };

  const submit = () =>
    attempt(async () => {
      onChange(await submitApplication(app.id, app.row_version));
      window.scrollTo?.({ top: 0 });
    });

  const remove = () =>
    attempt(async () => {
      await deleteApplication(app.id);
      navigate('/student/applications');
    });

  return (
    <>
      <Stepper steps={STEPS} current={step} className="mt-6" />
      <div className="mt-6" aria-live="polite">
        {errors.message && (
          <Callout tone="danger" className="mb-4">
            <p>{errors.message}</p>
            {stale && (
              <Button variant="secondary" size="sm" className="mt-3" onClick={onReload}>
                Reload application
              </Button>
            )}
          </Callout>
        )}
      </div>

      {step === 0 && (
        <AnswersForm
          app={app}
          answers={answers}
          onAnswer={(key, value) =>
            change(() =>
              setAnswers((current) => {
                const next = { ...current };
                if (value === undefined) delete next[key];
                else next[key] = value;
                return next;
              }),
            )
          }
          institution={institution}
          institutions={institutions.data}
          institutionsFailed={institutions.error !== null}
          onRetryInstitutions={institutions.reload}
          onInstitution={(value) => change(() => setInstitution(value))}
          reference={reference}
          onReference={(value) => change(() => setReference(value))}
          errors={errors.fields}
        />
      )}
      {step === 1 && (
        <>
          <EligibilityPanel evaluation={app.evaluation} />
          <Card title="Estimated benefit" className="mt-6">
            <BenefitPanel estimate={app.benefit_estimate} />
          </Card>
        </>
      )}
      {step === 2 && <DocumentsStep app={app} onChange={onChange} />}
      {step === 3 && (
        <div className="space-y-6">
          <MissingList app={app} onEdit={() => void goTo(0)} onDocuments={() => void goTo(2)} />
          <Answered app={app} />
          <label className="flex items-start gap-3 rounded-xl border border-line bg-surface p-4 text-sm text-ink-900">
            <input
              type="checkbox"
              checked={accepted}
              onChange={(event) => setAccepted(event.target.checked)}
              className="mt-0.5 h-4 w-4 accent-primary-700"
            />
            I declare that the information in this application is true to the best of my knowledge. I
            understand that I cannot change it after submitting, and that an authorised officer decides.
          </label>
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-line pt-5">
        {step > 0 && (
          <Button variant="secondary" disabled={busy} onClick={() => void goTo(step - 1)}>
            Back
          </Button>
        )}
        {step === 0 && (
          <Button variant="secondary" loading={busy} disabled={!dirty} onClick={() => void save()}>
            Save draft
          </Button>
        )}
        {step < STEPS.length - 1 ? (
          <Button disabled={busy} onClick={() => void goTo(step + 1)}>
            {dirty ? 'Save and continue' : 'Continue'}
          </Button>
        ) : (
          <Button
            loading={busy}
            disabled={!accepted || app.missing.length > 0}
            onClick={() => void submit()}
          >
            Submit application
          </Button>
        )}
        <span role="status" className="text-sm text-ink-700">
          {dirty ? 'You have unsaved changes.' : savedAt ? 'Draft saved.' : ''}
        </span>
        <Button
          variant="ghost"
          className="ml-auto text-danger-600"
          disabled={busy}
          onClick={() => setConfirmDelete(true)}
        >
          Delete draft
        </Button>
      </div>

      <Modal
        open={confirmDelete}
        title="Delete this draft?"
        description="Your answers will be removed. This cannot be undone."
        onClose={() => setConfirmDelete(false)}
        requireExplicitChoice
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirmDelete(false)}>
              Keep draft
            </Button>
            <Button
              variant="danger"
              loading={busy}
              onClick={() => void remove().then((done) => !done && setConfirmDelete(false))}
            >
              Delete draft
            </Button>
          </>
        }
      />
    </>
  );
}

interface AnswersFormProps {
  app: ApplicationDetail;
  answers: Answers;
  onAnswer: (key: string, value: Answers[string] | undefined) => void;
  institution: string;
  institutions: InstitutionRef[] | null;
  institutionsFailed: boolean;
  onRetryInstitutions: () => void;
  onInstitution: (value: string) => void;
  reference: string;
  onReference: (value: string) => void;
  errors: Record<string, string>;
}

function bySection(fields: FormFieldRow[]): Array<[string, FormFieldRow[]]> {
  const groups = new Map<string, FormFieldRow[]>();
  for (const field of fields) groups.set(field.section, [...(groups.get(field.section) ?? []), field]);
  return [...groups];
}

function AnswersForm(props: AnswersFormProps) {
  const { app, answers, onAnswer, errors } = props;
  const visible = useMemo(
    () => app.form_fields.filter((field) => isVisible(field, answers)),
    [app.form_fields, answers],
  );
  const profileMissing = app.missing.filter((item) => item.field.startsWith('profile.'));
  return (
    <div className="space-y-6">
      {profileMissing.length > 0 && (
        <Callout tone="warning" title="Your profile needs more details for this scheme">
          <p>{profileMissing.map((item) => item.issue).join(', ')}.</p>
          <ProfileLink app={app} />
        </Callout>
      )}
      <Card title={app.application_type === 'renewal' ? 'Institution and earlier award' : 'Institution'}>
        <div className="space-y-5">
          <SelectField
            label="Where do you study?"
            required
            value={props.institution}
            onChange={props.onInstitution}
            error={errors.institution_id}
            hint={props.institutions ? 'Fictional institutions registered for this scheme.' : 'Loading institutions…'}
            options={(props.institutions ?? []).map((item) => ({
              value: item.id,
              label: `${item.name}, ${item.district}`,
            }))}
          />
          {props.institutionsFailed && (
            <Button variant="secondary" size="sm" onClick={props.onRetryInstitutions}>
              Institutions could not be loaded. Try again
            </Button>
          )}
          {app.application_type === 'renewal' &&
            (app.prior_application_no ? (
              <p className="text-sm text-ink-700">
                Renews application <span className="font-mono">{app.prior_application_no}</span>.
              </p>
            ) : (
              <Input
                label="Reference number of your previous award"
                required
                maxLength={60}
                hint="An officer checks this number. Do not enter an Aadhaar number."
                value={props.reference}
                error={errors.prior_award_reference}
                onChange={(event) => props.onReference(event.target.value)}
              />
            ))}
        </div>
      </Card>
      {bySection(visible).map(([section, fields]) => (
        <Card key={section} title={sectionLabel(section)}>
          <div className="space-y-6">
            {fields.map((field) => (
              <Question
                key={field.field_key}
                field={field}
                value={answers[field.field_key]}
                error={errors[field.field_key]}
                onAnswer={(value) => onAnswer(field.field_key, value)}
              />
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}

interface QuestionProps {
  field: FormFieldRow;
  value: Answers[string] | undefined;
  error?: string;
  onAnswer: (value: Answers[string] | undefined) => void;
}

function Question({ field, value, error, onAnswer }: QuestionProps) {
  const common = { label: field.label, hint: field.help_text, error, required: field.required };
  const text = value === undefined ? '' : String(value);
  const options = (field.options ?? []).map((item) => ({
    value: String(item.value),
    label: String(item.label),
  }));
  const set = (next: string) => onAnswer(next === '' ? undefined : next);
  if (field.input_type === 'checkbox') {
    return (
      <ChoiceField
        {...common}
        value={value === undefined ? '' : value ? 'yes' : 'no'}
        onChange={(next) => onAnswer(next === 'yes')}
      />
    );
  }
  if (field.input_type === 'radio') {
    return <ChoiceField {...common} options={options} value={text} onChange={set} />;
  }
  if (field.input_type === 'select') {
    return <SelectField {...common} options={options} value={text} onChange={set} />;
  }
  const limits = field.validation ?? {};
  return (
    <Input
      {...common}
      hint={field.help_text ?? undefined}
      type={field.input_type === 'number' || field.input_type === 'date' ? field.input_type : 'text'}
      min={limits.min as number | undefined}
      max={limits.max as number | undefined}
      step={field.input_type === 'number' ? 'any' : undefined}
      value={text}
      onChange={(event) => set(event.target.value)}
    />
  );
}

function ProfileLink({ app }: { app: ApplicationDetail }) {
  return (
    <Link
      to={`/student/profile?return=/student/applications/${app.id}`}
      className={`${textLinkClass} mt-2 inline-block`}
    >
      Complete your profile
    </Link>
  );
}

function DocumentsStep({ app, onChange }: Pick<EditorProps, 'app' | 'onChange'>) {
  return (
    <div className="space-y-4">
      <Callout tone="warning" title="Use made-up documents only">
        This is an academic prototype. Do not upload real certificates, bank papers or identity cards.
      </Callout>
      <p className="text-sm text-ink-700">
        This list follows your answers. Files are kept as soon as you choose them, and you can replace them until you
        submit.
      </p>
      <DocumentSlots app={app} onChange={onChange} />
    </div>
  );
}

interface MissingListProps {
  app: ApplicationDetail;
  onEdit: () => void;
  onDocuments: () => void;
}

function MissingList({ app, onEdit, onDocuments }: MissingListProps) {
  if (app.missing.length === 0) {
    return (
      <Callout tone={app.evaluation.summary === 'conditions_not_met' ? 'warning' : 'info'} title="Ready to submit">
        {app.evaluation.summary === 'conditions_not_met'
          ? 'Everything is filled in, but one or more conditions do not appear to be met. Check your answers. You can still submit, and an officer decides.'
          : 'Everything is filled in and uploaded. Check your answers below.'}
      </Callout>
    );
  }
  const profile = app.missing.some((item) => item.field.startsWith('profile.'));
  const documents = app.missing.some((item) => item.field.startsWith('documents.'));
  const answers = app.missing.some((item) => !/^(profile|documents)\./.test(item.field));
  return (
    <Callout tone="warning" title="Complete these before submitting">
      <ul className="list-disc space-y-1 pl-5">
        {app.missing.map((item) => (
          <li key={item.field}>{item.issue}</li>
        ))}
      </ul>
      <div className="mt-3 flex flex-wrap items-center gap-4">
        {answers && (
          <Button variant="secondary" size="sm" onClick={onEdit}>
            Edit your answers
          </Button>
        )}
        {documents && (
          <Button variant="secondary" size="sm" onClick={onDocuments}>
            Upload documents
          </Button>
        )}
        {profile && <ProfileLink app={app} />}
      </div>
    </Callout>
  );
}

function Answered({ app }: { app: ApplicationDetail }) {
  const rows: Array<[string, string]> = [
    ['Name', app.student.full_name],
    ['Date of birth', app.student.dob ?? 'Not given'],
    ['Category and tribe', [app.student.category, app.student.tribe_name].filter(Boolean).join(', ') || 'Not given'],
    ['Home district', app.student.domicile_district ?? 'Not given'],
    ['Institution', app.institution?.name ?? 'Not chosen'],
    ...(app.application_type === 'renewal'
      ? ([['Previous award', app.prior_application_no ?? app.prior_award_reference ?? 'Not given']] as Array<
          [string, string]
        >)
      : []),
    ...app.form_fields
      .filter((field) => isVisible(field, app.form_data))
      .map((field): [string, string] => [field.label, answerText(field, app.form_data)]),
  ];
  return (
    <Card title="Your answers">
      <dl className="divide-y divide-line text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="grid gap-1 py-2.5 sm:grid-cols-2 sm:gap-4">
            <dt className="text-ink-700">{label}</dt>
            <dd className="font-medium text-ink-900">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

function SubmittedView({ app, onChange }: Pick<EditorProps, 'app' | 'onChange'>) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const withdraw = async () => {
    setBusy(true);
    setProblem(null);
    try {
      onChange(await withdrawApplication(app.id, app.row_version, reason));
      setOpen(false);
    } catch (caught) {
      setProblem(apiErrorInfo(caught).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mt-6 space-y-6">
      <Callout tone="info" title={statusInfo(app.status).label}>
        <p>
          {statusInfo(app.status).next}
          {app.current_stage_label && ` Current stage: ${app.current_stage_label}.`}
        </p>
      </Callout>
      <Card title="Timeline">
        <Timeline items={app.timeline} />
      </Card>
      <Answered app={app} />
      <Card title="Eligibility check when you submitted">
        <EligibilityPanel evaluation={app.evaluation} />
      </Card>
      <Card title="Documents you submitted">
        <DocumentSlots app={app} />
      </Card>
      <Card title="Estimated benefit">
        <BenefitPanel estimate={app.benefit_estimate} />
      </Card>
      {app.can_withdraw && (
        <Button variant="secondary" onClick={() => setOpen(true)}>
          Withdraw application
        </Button>
      )}
      <Modal
        open={open}
        title="Withdraw this application?"
        description="It will not be reviewed. You can start a new application afterwards."
        onClose={() => setOpen(false)}
        requireExplicitChoice
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              Keep application
            </Button>
            <Button variant="danger" loading={busy} onClick={() => void withdraw()}>
              Withdraw
            </Button>
          </>
        }
      >
        <Textarea
          label="Reason (optional)"
          maxLength={500}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
        {problem && (
          <Callout tone="danger" className="mt-3">
            {problem}
          </Callout>
        )}
      </Modal>
    </div>
  );
}
