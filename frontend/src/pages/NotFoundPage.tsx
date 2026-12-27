import { Link } from 'react-router-dom';
import { EmptyState } from '../components/ui';

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-xl px-4 py-20">
      <EmptyState
        title="Page not found"
        description="The page you requested does not exist in this prototype."
        action={
          <Link to="/" className="text-sm font-medium text-primary-700 underline">
            Return to the home page
          </Link>
        }
      />
    </div>
  );
}
