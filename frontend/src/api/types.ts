/** Authentication / identity DTOs mirrored from backend `app/schemas/auth.py`. */

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  mobile: string | null;
  roles: string[];
  status: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: UserSummary;
}

export interface MessageResponse {
  message: string;
}

export interface ForgotPasswordResponse extends MessageResponse {
  /** Present only when the backend runs with ENV=development. */
  dev_token?: string;
}

export interface StudentProfile {
  student_code: string;
  dob: string | null;
  gender: string | null;
  domicile_state_code: string | null;
  domicile_district: string | null;
  category: string | null;
  tribe_name: string | null;
  is_pvtg: boolean | null;
  guardian_status: string | null;
  father_name: string | null;
  mother_name: string | null;
  guardian_name: string | null;
  father_annual_income: string | null;
  mother_annual_income: string | null;
  guardian_annual_income: string | null;
  income_certificate_ref: string | null;
  disability_status: boolean;
  disability_percent: string | null;
  bank_account_masked: string | null;
  bank_ifsc: string | null;
  bank_account_active: boolean | null;
  bank_aadhaar_linked: boolean | null;
  bank_mobile_linked: boolean | null;
  updated_at: string | null;
}

export interface OfficerProfile {
  designation: string | null;
  official_ref: string | null;
  phone: string | null;
}

export interface MeResponse {
  id: string;
  email: string;
  full_name: string;
  mobile: string | null;
  status: string;
  roles: string[];
  permissions: string[];
  must_change_password: boolean;
  student_profile: StudentProfile | null;
  officer_profile: OfficerProfile | null;
}
