import { Link } from 'react-router-dom';
import { EmptyState } from '../../components/ui';
import { listApplications } from '../../features/applications/api';
import { PageState, PageTitle } from '../../features/applications/PageState';
import { ApplicationCards } from '../../features/applications/panels';
import { useLoad } from '../../features/applications/useLoad';
import { primaryLinkClass } from '../../lib/linkStyles';

export function StudentApplicationsPage() {
  const { data, error, reload } = useLoad(listApplications);
  return (
    <div className="mx-auto max-w-4xl">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <PageTitle title="My applications" />
        <Link to="/student/apply" className={primaryLinkClass}>
          New application
        </Link>
      </div>
      {!data && <PageState error={error} onRetry={reload} />}
      {data && (
        <div className="mt-6">
          {data.length > 0 ? (
            <ApplicationCards items={data} />
          ) : (
            <EmptyState title="No applications yet" description="Start with “New application”." />
          )}
        </div>
      )}
    </div>
  );
}
