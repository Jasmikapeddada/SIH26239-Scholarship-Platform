import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Button, Callout, Card, Input } from '../../components/ui';
import { getProfile, saveProfile, type ProfileData } from '../../features/applications/api';
import { ChoiceField, SelectField, type Option } from '../../features/applications/fields';
import { PageState, PageTitle } from '../../features/applications/PageState';
import { useLoad } from '../../features/applications/useLoad';
import { useAuth } from '../../features/auth/auth-context';
import { EMPTY_FORM_ERRORS, formErrorsFrom } from '../../features/auth/formErrors';
import { getPublicMeta } from '../../features/schemes/api';
import { primaryLinkClass } from '../../lib/linkStyles';

type Values = Record<string, string>;

const TEXT = [
  'full_name',
  'dob',
  'gender',
  'domicile_state_code',
  'domicile_district',
  'category',
  'tribe_name',
  'guardian_status',
  'father_name',
  'mother_name',
  'guardian_name',
  'father_annual_income',
  'mother_annual_income',
  'guardian_annual_income',
  'disability_percent',
  'bank_ifsc',
  'bank_account_type',
] as const;
const YES_NO_FIELDS = [
  'is_pvtg',
  'disability_status',
  'bank_account_active',
  'bank_aadhaar_linked',
  'bank_mobile_linked',
] as const;

const options = (pairs: Record<string, string>): Option[] =>
  Object.entries(pairs).map(([value, label]) => ({ value, label }));
const GENDERS = options({
  female: 'Female',
  male: 'Male',
  other: 'Other',
  prefer_not_to_say: 'Prefer not to say',
});
const CATEGORIES = options({
  ST: 'Scheduled Tribe (ST)',
  SC: 'Scheduled Caste (SC)',
  OBC: 'Other Backward Class (OBC)',
  GENERAL: 'General',
  OTHER: 'Other',
});
const GUARDIANS = options({
  both_parents: 'Both parents',
  one_parent_alive: 'One parent alive',
  orphan_supported_by_guardian: 'Orphan, supported by a guardian',
});
const ACCOUNTS = options({
  scheduled_bank_account: 'Account in a scheduled bank',
  other: 'Other account',
});

function toValues(profile: ProfileData): Values {
  const values: Values = { bank_account_last4: '' };
  for (const key of TEXT) values[key] = profile[key] === null ? '' : String(profile[key] ?? '');
  for (const key of ['father_annual_income', 'mother_annual_income', 'guardian_annual_income', 'disability_percent']) {
    if (values[key]) values[key] = String(Number(values[key]));
  }
  for (const key of YES_NO_FIELDS) {
    const value = profile[key];
    values[key] = value === true ? 'yes' : value === false ? 'no' : '';
  }
  return values;
}

function toBody(values: Values): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const key of TEXT) body[key] = values[key].trim() || null;
  for (const key of YES_NO_FIELDS) body[key] = values[key] ? values[key] === 'yes' : null;
  body.bank_ifsc = values.bank_ifsc.trim().toUpperCase() || null;
  if (values.bank_account_last4) body.bank_account_last4 = values.bank_account_last4;
  // Send only the incomes that belong to the chosen family situation.
  if (values.guardian_status === 'orphan_supported_by_guardian') {
    body.father_annual_income = null;
    body.mother_annual_income = null;
  }
  if (values.disability_status !== 'yes') body.disability_percent = null;
  return body;
}

export function StudentProfilePage() {
  const { reloadUser } = useAuth();
  const [params] = useSearchParams();
  const back = params.get('return') ?? '';
  const load = useCallback(async () => {
    const [profile, meta] = await Promise.all([getProfile(), getPublicMeta()]);
    return { profile, meta };
  }, []);
  const { data, error, reload } = useLoad(load);
  const [values, setValues] = useState<Values | null>(null);
  const [masked, setMasked] = useState<string | null>(null);
  const [missing, setMissing] = useState<string[]>([]);
  const [errors, setErrors] = useState(EMPTY_FORM_ERRORS);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!data) return;
    setValues(toValues(data.profile.profile));
    setMasked(data.profile.profile.bank_account_masked);
    setMissing(data.profile.missing_fields.map((item) => item.issue));
  }, [data]);

  if (!data || !values) {
    return (
      <div className="mx-auto max-w-3xl">
        <PageTitle title="My profile" />
        <PageState error={error} onRetry={reload} />
      </div>
    );
  }

  const set = (key: string) => (value: string) => {
    setSaved(false);
    setValues((current) => ({ ...current, [key]: value }));
  };
  const field = (key: string) => ({ value: values[key], error: errors.fields[key], onChange: set(key) });
  const input = (key: string) => ({
    value: values[key],
    error: errors.fields[key],
    onChange: (event: { target: { value: string } }) => set(key)(event.target.value),
  });
  const amount = (key: string) => ({ ...input(key), type: 'number', min: 0, step: 'any', inputMode: 'decimal' as const });

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setErrors(EMPTY_FORM_ERRORS);
    try {
      const response = await saveProfile(toBody(values));
      setValues(toValues(response.profile));
      setMasked(response.profile.bank_account_masked);
      setMissing(response.missing_fields.map((item) => item.issue));
      setSaved(true);
      await reloadUser().catch(() => undefined);
    } catch (caught) {
      setErrors(formErrorsFrom(caught));
    } finally {
      setSaving(false);
    }
  };

  const orphan = values.guardian_status === 'orphan_supported_by_guardian';
  const parents = values.guardian_status === 'both_parents' || values.guardian_status === 'one_parent_alive';

  return (
    <div className="mx-auto max-w-3xl">
      <PageTitle title="My profile">
        These details are used in every application. Use fictional details only, and never enter an
        Aadhaar number or a full bank account number.
      </PageTitle>
      <form onSubmit={(event) => void submit(event)} noValidate className="mt-6 space-y-6">
        <Card title="About you">
          <div className="grid gap-5 sm:grid-cols-2">
            <Input label="Full name" required autoComplete="name" {...input('full_name')} />
            <Input label="Date of birth" type="date" required {...input('dob')} />
            <SelectField label="Gender" options={GENDERS} {...field('gender')} />
            <SelectField
              label="Home State/UT"
              required
              hint="Your application is handled by your home State/UT."
              options={data.meta.states.map((state) => ({ value: state.code, label: state.name }))}
              {...field('domicile_state_code')}
            />
            <Input label="Home district" required {...input('domicile_district')} />
            <SelectField label="Category" required options={CATEGORIES} {...field('category')} />
            <Input
              label="Tribe"
              required
              hint="As written on your ST certificate."
              {...input('tribe_name')}
            />
            <ChoiceField
              label="Do you belong to a Particularly Vulnerable Tribal Group (PVTG)?"
              {...field('is_pvtg')}
            />
          </div>
        </Card>
        <Card title="Family" description="Income is needed only for Pre-Matric and Post-Matric applications.">
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <ChoiceField label="Who supports you?" options={GUARDIANS} {...field('guardian_status')} />
            </div>
            <Input label="Father's name" {...input('father_name')} />
            <Input label="Mother's name" {...input('mother_name')} />
            {parents && (
              <>
                <Input
                  label="Father's yearly income (₹)"
                  hint={values.guardian_status === 'both_parents' ? 'Enter 0 if there is no income.' : 'Enter only the surviving parent’s income.'}
                  {...amount('father_annual_income')}
                />
                <Input label="Mother's yearly income (₹)" {...amount('mother_annual_income')} />
              </>
            )}
            {orphan && (
              <>
                <Input label="Guardian's name" {...input('guardian_name')} />
                <Input label="Guardian's yearly income (₹)" {...amount('guardian_annual_income')} />
              </>
            )}
          </div>
        </Card>
        <Card title="Disability">
          <div className="grid gap-5 sm:grid-cols-2">
            <ChoiceField label="Do you have a disability?" {...field('disability_status')} />
            {values.disability_status === 'yes' && (
              <Input
                label="Disability percentage"
                hint="From your disability certificate."
                {...amount('disability_percent')}
              />
            )}
          </div>
        </Card>
        <Card title="Bank account" description="Payments are simulated. No real account is contacted.">
          <div className="grid gap-5 sm:grid-cols-2">
            <SelectField label="Type of account" options={ACCOUNTS} {...field('bank_account_type')} />
            <Input
              label="Last 4 digits of the account number"
              inputMode="numeric"
              maxLength={4}
              hint={masked ? `On file: ${masked}. Leave empty to keep it.` : 'Only these 4 digits are stored.'}
              {...input('bank_account_last4')}
            />
            <Input label="IFSC" maxLength={11} hint="Example: SYNB0000001" {...input('bank_ifsc')} />
            <ChoiceField label="Is the account active?" {...field('bank_account_active')} />
            <ChoiceField label="Is it linked with Aadhaar?" {...field('bank_aadhaar_linked')} />
            <ChoiceField label="Is it linked with your mobile number?" {...field('bank_mobile_linked')} />
          </div>
        </Card>
        <div aria-live="polite">
          {errors.message && <Callout tone="danger">{errors.message}</Callout>}
          {saved && (
            <Callout tone="info" title="Profile saved">
              {missing.length > 0 ? `Still needed for every scheme: ${missing.join(', ')}.` : 'The basic details are complete.'}
            </Callout>
          )}
        </div>
        <div className="flex flex-wrap gap-3">
          <Button type="submit" loading={saving}>
            Save profile
          </Button>
          {saved && (
            <Link
              to={back.startsWith('/student/') ? back : '/student/apply'}
              className={primaryLinkClass}
            >
              {back.startsWith('/student/') ? 'Return to your application' : 'Check eligibility and apply'}
            </Link>
          )}
        </div>
      </form>
    </div>
  );
}
