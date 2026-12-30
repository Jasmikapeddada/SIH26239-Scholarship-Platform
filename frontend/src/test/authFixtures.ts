import type {
  AuthResponse,
  MeResponse,
  OfficerProfile,
  StudentProfile,
  UserSummary,
} from '../api/types';
import { errorResponse } from './mockApi';

export function studentProfile(overrides: Partial<StudentProfile> = {}): StudentProfile {
  return {
    student_code: 'SYN-STU-0001',
    dob: null,
    gender: null,
    domicile_state_code: null,
    domicile_district: null,
    category: null,
    tribe_name: null,
    is_pvtg: null,
    guardian_status: null,
    father_name: null,
    mother_name: null,
    guardian_name: null,
    father_annual_income: null,
    mother_annual_income: null,
    guardian_annual_income: null,
    income_certificate_ref: null,
    disability_status: false,
    disability_percent: null,
    bank_account_masked: null,
    bank_ifsc: null,
    bank_account_type: null,
    bank_account_active: null,
    bank_aadhaar_linked: null,
    bank_mobile_linked: null,
    updated_at: null,
    ...overrides,
  };
}

export function makeMe(roles: string[], overrides: Partial<MeResponse> = {}): MeResponse {
  return {
    id: '00000000-0000-4000-8000-000000000001',
    email: 'synthetic.user@example.test',
    full_name: 'Synthetic User',
    mobile: null,
    status: 'active',
    roles,
    permissions: ['application:create_own'],
    must_change_password: false,
    student_profile: null,
    officer_profile: null,
    ...overrides,
  };
}

export const STUDENT_ME: MeResponse = makeMe(['STUDENT'], {
  id: '00000000-0000-4000-8000-000000000010',
  email: 'student@example.test',
  full_name: 'Synthetic Student',
  student_profile: studentProfile(),
});

const OFFICER_PROFILE: OfficerProfile = {
  designation: 'Tribal Welfare Officer',
  official_ref: 'SYN-OFF-001',
  phone: null,
};

export const OFFICER_ME: MeResponse = makeMe(['DISTRICT_OFFICER'], {
  id: '00000000-0000-4000-8000-000000000020',
  email: 'district.officer@example.test',
  full_name: 'Synthetic District Officer',
  permissions: ['application:review_scoped', 'ai:rerun_scoped'],
  officer_profile: OFFICER_PROFILE,
});

export const FORCED_OFFICER_ME: MeResponse = { ...OFFICER_ME, must_change_password: true };

export const ADMIN_ME: MeResponse = makeMe(['ADMIN'], {
  id: '00000000-0000-4000-8000-000000000030',
  email: 'admin@example.test',
  full_name: 'Synthetic Administrator',
  permissions: ['user:manage', 'scheme:manage', 'audit:read'],
});

export function authFor(me: MeResponse, token = 'test-access-token'): AuthResponse {
  const user: UserSummary = {
    id: me.id,
    email: me.email,
    full_name: me.full_name,
    mobile: me.mobile,
    roles: me.roles,
    status: me.status,
  };
  return { access_token: token, token_type: 'bearer', expires_in: 1200, user };
}

/** Standard reply for a browser with no valid refresh cookie. */
export function unauthenticatedRefresh(): Response {
  return errorResponse(
    401,
    'UNAUTHENTICATED',
    'Session is missing or has expired. Please sign in again.',
  );
}
