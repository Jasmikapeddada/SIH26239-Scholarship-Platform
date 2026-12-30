import { Outlet, useLocation } from 'react-router-dom';
import { AppShell, type NavItem } from '../../components/layout/AppShell';
import { PortalTopbar } from '../../features/auth/PortalTopbar';

const NAV: NavItem[] = [
  { key: 'dashboard', label: 'Dashboard', to: '/student' },
  { key: 'schemes', label: 'Schemes', to: '/student/schemes' },
  { key: 'apply', label: 'Check and apply', to: '/student/apply' },
  { key: 'applications', label: 'My applications', to: '/student/applications' },
  { key: 'profile', label: 'My profile', to: '/student/profile' },
  { key: 'notifications', label: 'Notifications', to: '/student/notifications' },
];

/** Student portal shell. */
export function StudentLayout() {
  const location = useLocation();
  const activeKey = location.pathname.split('/')[2] || 'dashboard';
  return (
    <AppShell portalName="Student Portal" navItems={NAV} activeKey={activeKey} topbar={<PortalTopbar />}>
      <Outlet />
    </AppShell>
  );
}
