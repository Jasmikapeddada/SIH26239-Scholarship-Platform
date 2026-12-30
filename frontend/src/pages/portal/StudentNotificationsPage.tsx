import { useCallback, useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge, Button, Callout, EmptyState } from '../../components/ui';
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  type NotificationItem,
} from '../../features/applications/api';
import { PageState, PageTitle } from '../../features/applications/PageState';
import { useLoad } from '../../features/applications/useLoad';
import { apiErrorMessage } from '../../features/schemes/errors';
import { formatTimestamp } from '../../features/schemes/format';
import { cn } from '../../lib/cn';
import { textLinkClass } from '../../lib/linkStyles';

export function StudentNotificationsPage() {
  const [page, setPage] = useState(1);
  const load = useCallback(() => listNotifications(page), [page]);
  const { data, error, reload } = useLoad(load);
  const [actionError, setActionError] = useState<string | null>(null);

  const run = (action: Promise<unknown>) => {
    setActionError(null);
    action.then(reload).catch((caught: unknown) => setActionError(apiErrorMessage(caught)));
  };
  const open = (item: NotificationItem) => {
    // Opening the application matters more than the read mark, so a failure is ignored here.
    if (!item.read_at) void markNotificationRead(item.id).catch(() => undefined);
  };

  return (
    <div className="mx-auto max-w-3xl">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <PageTitle title="Notifications" />
        {data && data.unread > 0 && (
          <Button variant="secondary" onClick={() => run(markAllNotificationsRead())}>
            Mark all as read
          </Button>
        )}
      </div>
      {actionError && (
        <Callout tone="danger" className="mt-4">
          {actionError}
        </Callout>
      )}
      {!data && <PageState error={error} onRetry={reload} />}
      {data && data.items.length === 0 && (
        <EmptyState
          className="mt-6"
          title="No notifications"
          description="You will be told here when the status of an application changes."
        />
      )}
      {data && data.items.length > 0 && (
        <ul className="mt-6 divide-y divide-line rounded-xl border border-line bg-surface">
          {data.items.map((item) => (
            <li key={item.id} className={cn('px-5 py-4 text-sm', !item.read_at && 'bg-primary-50')}>
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold text-ink-900">{item.title}</p>
                {!item.read_at && <Badge tone="info">New</Badge>}
              </div>
              <p className="mt-1 text-ink-700">{item.body}</p>
              <p className="mt-1 text-xs text-ink-700">{formatTimestamp(item.created_at)}</p>
              <div className="mt-2 flex flex-wrap gap-4">
                {item.entity_type === 'application' && item.entity_id && (
                  <Link
                    to={`/student/applications/${item.entity_id}`}
                    onClick={() => open(item)}
                    className={textLinkClass}
                  >
                    Open application
                  </Link>
                )}
                {!item.read_at && (
                  <button
                    type="button"
                    className={textLinkClass}
                    onClick={() => run(markNotificationRead(item.id))}
                  >
                    Mark as read
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {data && data.pages > 1 && (
        <div className="mt-4 flex items-center gap-3 text-sm text-ink-700">
          <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Newer
          </Button>
          Page {data.page} of {data.pages}
          <Button
            variant="secondary"
            size="sm"
            disabled={page >= data.pages}
            onClick={() => setPage(page + 1)}
          >
            Older
          </Button>
        </div>
      )}
    </div>
  );
}
