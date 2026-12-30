import { Outlet, useLocation } from 'react-router-dom';
import { AppShell, type NavItem } from '../../components/layout/AppShell';
import { PortalTopbar } from '../../features/auth/PortalTopbar';

const NAV: NavItem[] = [
  { key: 'dashboard', label: 'Dashboard', to: '/admin' },
  { key: 'schemes', label: 'Schemes', to: '/admin/schemes' },
];

/** Admin portal shell with dashboard and scheme configuration routes. */
export function AdminLayout() {
  const location = useLocation();
  const activeKey = location.pathname.startsWith('/admin/schemes') ? 'schemes' : 'dashboard';
  return (
    <AppShell portalName="Admin Portal" navItems={NAV} activeKey={activeKey} topbar={<PortalTopbar />}>
      <Outlet />
    </AppShell>
  );
}
