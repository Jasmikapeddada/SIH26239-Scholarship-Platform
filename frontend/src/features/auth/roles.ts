import type { MeResponse } from '../../api/types';

export type Portal = 'student' | 'officer' | 'admin';

export const OFFICER_ROLES = [
  'INSTITUTION_OFFICER',
  'DISTRICT_OFFICER',
  'STATE_OFFICER',
  'CENTRAL_OFFICER',
  'SELECTION_COMMITTEE',
] as const;

export const PORTAL_ROLES: Record<Portal, readonly string[]> = {
  student: ['STUDENT'],
  officer: OFFICER_ROLES,
  admin: ['ADMIN'],
};

export const PORTAL_HOME: Record<Portal, string> = {
  student: '/student',
  officer: '/officer',
  admin: '/admin',
};

export const ROLE_LABELS: Record<string, string> = {
  STUDENT: 'Student',
  INSTITUTION_OFFICER: 'Institution Officer',
  DISTRICT_OFFICER: 'District Officer',
  STATE_OFFICER: 'State Officer',
  CENTRAL_OFFICER: 'Central Officer',
  SELECTION_COMMITTEE: 'Selection Committee',
  ADMIN: 'Administrator',
};

export function roleLabel(role: string): string {
  return ROLE_LABELS[role] ?? role;
}

/** Landing portal for a role list; ADMIN > officer roles > STUDENT. */
export function portalForRoles(roles: readonly string[] | undefined): Portal | null {
  if (!roles || roles.length === 0) return null;
  if (roles.includes('ADMIN')) return 'admin';
  if (roles.some((role) => (OFFICER_ROLES as readonly string[]).includes(role))) {
    return 'officer';
  }
  if (roles.includes('STUDENT')) return 'student';
  return null;
}

/** Where an unauthenticated visitor of a protected path should sign in. */
export function loginPathForPath(pathname: string): string {
  if (pathname.startsWith('/officer') || pathname.startsWith('/admin')) {
    return '/login/officer';
  }
  return '/login/student';
}

/**
 * Post-login destination: forced password change first, else the user's portal,
 * honouring a safe in-portal `from` path recorded by the route guard.
 */
export function postAuthTarget(
  user: Pick<MeResponse, 'roles' | 'must_change_password'>,
  state: unknown,
): string {
  if (user.must_change_password) return '/change-password';
  const portal = portalForRoles(user.roles);
  if (!portal) return '/forbidden';
  const home = PORTAL_HOME[portal];
  const from = (state as { from?: unknown } | null)?.from;
  if (
    typeof from === 'string' &&
    from.startsWith(`${home}/`) &&
    !from.includes('//') &&
    !from.startsWith('/login')
  ) {
    return from;
  }
  return home;
}
