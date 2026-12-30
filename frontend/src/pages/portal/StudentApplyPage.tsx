import { useCallback, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import type { ApplicationType } from '../../api/types';
import { Button, Callout, Card } from '../../components/ui';
import { createApplication, precheck, type Evaluation } from '../../features/applications/api';
import { ChoiceField, SelectField } from '../../features/applications/fields';
import { PageState, PageTitle } from '../../features/applications/PageState';
import { EligibilityPanel } from '../../features/applications/panels';
import { useLoad } from '../../features/applications/useLoad';
import { listPublicSchemes } from '../../features/schemes/api';
import { apiErrorInfo } from '../../features/schemes/errors';
import { textLinkClass } from '../../lib/linkStyles';

/** Choose a scheme, see the conditions against the saved profile, then start a draft. */
export function StudentApplyPage() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const load = useCallback(() => listPublicSchemes(), []);
  const { data, error, reload } = useLoad(load);
  const [busy, setBusy] = useState<'check' | 'start' | null>(null);
  const [result, setResult] = useState<Evaluation | null>(null);
  const [problem, setProblem] = useState<{ message: string; existing?: string } | null>(null);

  const schemes = (data?.items ?? []).filter((scheme) => scheme.status === 'active');
  const requested = params.get('scheme') ?? '';
  const code = schemes.some((scheme) => scheme.code === requested) ? requested : '';
  const type: ApplicationType = params.get('type') === 'renewal' ? 'renewal' : 'fresh';

  const choose = (next: { scheme?: string; type?: string }) => {
    setResult(null);
    setProblem(null);
    setParams({ scheme: next.scheme ?? code, type: next.type ?? type }, { replace: true });
  };

  const run = async (kind: 'check' | 'start') => {
    setBusy(kind);
    setProblem(null);
    try {
      if (kind === 'check') {
        setResult(await precheck(code, type));
      } else {
        const created = await createApplication(code, type);
        navigate(`/student/applications/${created.id}`);
      }
    } catch (caught) {
      const info = apiErrorInfo(caught);
      setProblem({
        message: info.message,
        existing: info.details.find((detail) => detail.field === 'application_id')?.issue,
      });
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mx-auto max-w-3xl">
      <PageTitle title="Check eligibility and apply">
        The check uses your saved{' '}
        <Link to="/student/profile" className={textLinkClass}>
          profile
        </Link>
        . It is a guide, not a decision, and you can apply whatever it says.
      </PageTitle>
      {!data && <PageState error={error} onRetry={reload} />}
      {data && (
        <>
          <Card className="mt-6">
            <div className="space-y-5">
              <SelectField
                label="Scheme"
                value={code}
                onChange={(scheme) => choose({ scheme })}
                options={schemes.map((scheme) => ({ value: scheme.code, label: scheme.name }))}
              />
              <ChoiceField
                label="What are you applying for?"
                value={type}
                onChange={(value) => choose({ type: value })}
                options={[
                  { value: 'fresh', label: 'New application' },
                  { value: 'renewal', label: 'Renewal of an earlier award' },
                ]}
              />
              <div className="flex flex-wrap gap-3">
                <Button
                  variant="secondary"
                  disabled={!code || busy !== null}
                  loading={busy === 'check'}
                  onClick={() => void run('check')}
                >
                  Check eligibility
                </Button>
                <Button
                  disabled={!code || busy !== null}
                  loading={busy === 'start'}
                  onClick={() => void run('start')}
                >
                  Start application
                </Button>
              </div>
            </div>
          </Card>
          {problem && (
            <Callout tone="danger" className="mt-4">
              <p>{problem.message}</p>
              {problem.existing && (
                <Link to={`/student/applications/${problem.existing}`} className={textLinkClass}>
                  Open your existing application
                </Link>
              )}
            </Callout>
          )}
          {result && (
            <section aria-label="Eligibility check result" aria-live="polite" className="mt-6">
              <EligibilityPanel evaluation={result} />
            </section>
          )}
        </>
      )}
    </div>
  );
}
