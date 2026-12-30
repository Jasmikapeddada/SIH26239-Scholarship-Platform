import { Link } from 'react-router-dom';
import { Callout, Card, EmptyState } from '../../components/ui';
import { getDashboard } from '../../features/applications/api';
import { PageState, PageTitle } from '../../features/applications/PageState';
import { ApplicationCards } from '../../features/applications/panels';
import { useLoad } from '../../features/applications/useLoad';
import { useAuth } from '../../features/auth/auth-context';
import { primaryLinkClass, textLinkClass } from '../../lib/linkStyles';

/** Student dashboard (`/student`). */
export function StudentPortal() {
  const { user } = useAuth();
  const { data, error, reload } = useLoad(getDashboard);
  if (!user) return null;
  const drafts = data?.applications.filter((item) => item.status === 'DRAFT') ?? [];
  return (
    <div className="mx-auto max-w-4xl">
      <PageTitle title={`Welcome, ${data?.full_name ?? user.full_name}`} />
      {user.student_profile && (
        <p className="mt-1 text-sm text-ink-700">
          Student reference:{' '}
          <span className="font-mono text-ink-900">{user.student_profile.student_code}</span>
        </p>
      )}
      {!data && <PageState error={error} onRetry={reload} />}
      {data && (
        <>
          {data.profile_completeness < 100 && (
            <Callout tone="warning" title="Complete your profile first" className="mt-6">
              <p>
                {data.profile_completeness}% of the details every scheme needs are filled in.{' '}
                <Link to="/student/profile" className={textLinkClass}>
                  Complete profile
                </Link>
              </p>
            </Callout>
          )}
          {drafts.length > 0 && (
            <Callout tone="info" title="Not submitted yet" className="mt-4">
              You have {drafts.length} draft {drafts.length === 1 ? 'application' : 'applications'}.
              Nobody can review a draft until you submit it.
            </Callout>
          )}
          <dl className="mt-6 grid gap-4 sm:grid-cols-3">
            {[
              ['Active applications', data.active_applications_count],
              ['Corrections to make', data.corrections_pending_count],
              ['Unread notifications', data.unread_notifications],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl border border-line bg-surface px-5 py-4 shadow-card">
                <dt className="text-sm text-ink-700">{label}</dt>
                <dd className="mt-1 text-2xl font-semibold text-ink-900">{value}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold text-ink-900">Your applications</h2>
            <Link to="/student/apply" className={primaryLinkClass}>
              Check eligibility and apply
            </Link>
          </div>
          <div className="mt-4">
            {data.applications.length > 0 ? (
              <ApplicationCards items={data.applications} />
            ) : (
              <EmptyState
                title="No applications yet"
                description="Choose a scheme to check the conditions and start an application."
              />
            )}
          </div>
        </>
      )}
      <Card title="Your account" className="mt-8">
        <dl className="grid gap-4 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-ink-700">Email</dt>
            <dd className="font-medium text-ink-900">{user.email}</dd>
          </div>
          <div>
            <dt className="text-ink-700">Account status</dt>
            <dd className="font-medium capitalize text-ink-900">{user.status}</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
