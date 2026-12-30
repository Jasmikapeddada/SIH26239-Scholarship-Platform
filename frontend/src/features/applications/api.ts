/** Student profile, applications and notifications (backend `app/schemas/applications.py`). */

import { api } from '../../api/client';
import type { ApplicationType, FormFieldRow, StudentProfile } from '../../api/types';

export interface MissingItem {
  field: string;
  issue: string;
}

export type ProfileData = StudentProfile & { full_name: string };

export interface ProfileResponse {
  profile: ProfileData;
  missing_fields: MissingItem[];
  completeness_percent: number;
}

export interface EvaluationResult {
  rule_code: string;
  name: string | null;
  outcome: string;
  /** Who acts next: the student, the uploaded document, or an officer. */
  checked_by: 'student' | 'documents' | 'officer' | 'review' | null;
  message: string;
  field_key: string;
  source_reference: string | null;
}

export type EvaluationSummary =
  | 'conditions_not_met'
  | 'information_needed'
  | 'officer_review'
  | 'no_problem_found';

export interface Evaluation {
  summary: EvaluationSummary;
  evaluated_at: string;
  results: EvaluationResult[];
  disclaimer: string;
}

export interface ApplicationSummary {
  id: string;
  application_no: string | null;
  scheme: { code: string; name: string; short_name: string };
  academic_year: string;
  application_type: ApplicationType;
  status: string;
  current_stage_label: string | null;
  ai_status: string;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface InstitutionRef {
  id: string;
  code: string;
  name: string;
  management_type: string;
  state_code: string;
  district: string;
}

export interface DocumentFile {
  id: string;
  version_no: number;
  filename: string;
  mime_type: string;
  size_bytes: number;
  uploaded_at: string;
  carried_forward: boolean;
}

export interface DocumentSlot {
  slot_key: string;
  label: string;
  description: string | null;
  requirement_type: string;
  needed: 'yes' | 'no' | 'maybe' | 'optional';
  accepted_formats: string[];
  max_size_mb: number;
  is_identity: boolean;
  file: DocumentFile | null;
  earlier_files: DocumentFile[];
  same_file_as: string[];
}

export interface BenefitLine {
  label: string;
  status: string;
  rate: number | null;
  months: number | null;
  amount: number | null;
  note: string | null;
}

export interface TimelineItem {
  id: number;
  from_status: string | null;
  to_status: string;
  action: string | null;
  actor_role: string | null;
  remarks: string | null;
  reason: string | null;
  created_at: string;
}

export type Answer = string | number | boolean;
export type Answers = Record<string, Answer>;

export interface ApplicationDetail extends ApplicationSummary {
  row_version: number;
  revision_no: number;
  version_label: string;
  form_data: Answers;
  form_fields: FormFieldRow[];
  institution: InstitutionRef | null;
  prior_application_no: string | null;
  prior_award_reference: string | null;
  student: ProfileData;
  missing: MissingItem[];
  documents: DocumentSlot[];
  evaluation: Evaluation;
  benefit_estimate: { simulated_total: number; lines: BenefitLine[] };
  timeline: TimelineItem[];
  can_edit: boolean;
  can_withdraw: boolean;
  disclaimer: string;
}

export interface Dashboard {
  student_code: string;
  full_name: string;
  profile_completeness: number;
  active_applications_count: number;
  corrections_pending_count: number;
  unread_notifications: number;
  applications: ApplicationSummary[];
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string;
  entity_type: string | null;
  entity_id: string | null;
  read_at: string | null;
  created_at: string;
}

export interface NotificationPage {
  items: NotificationItem[];
  total: number;
  page: number;
  pages: number;
  unread: number;
}

export const getProfile = () => api.get<ProfileResponse>('/students/me/profile');
export const saveProfile = (body: Record<string, unknown>) =>
  api.put<ProfileResponse>('/students/me/profile', body);
export const getDashboard = () => api.get<Dashboard>('/students/me/dashboard');
export const precheck = (schemeCode: string, type: ApplicationType) =>
  api.post<Evaluation>('/students/me/eligibility-precheck', {
    scheme_code: schemeCode,
    application_type: type,
  });

export const listInstitutions = (schemeCode: string, academicYear: string) =>
  api.get<InstitutionRef[]>(
    `/schemes/${encodeURIComponent(schemeCode)}/institutions?academic_year=${academicYear}`,
  );

export const listApplications = () => api.get<ApplicationSummary[]>('/applications');
export const getApplication = (id: string) =>
  api.get<ApplicationDetail>(`/applications/${encodeURIComponent(id)}`);
export const createApplication = (schemeCode: string, type: ApplicationType) =>
  api.post<ApplicationDetail>('/applications', { scheme_code: schemeCode, application_type: type });
export const saveApplication = (
  id: string,
  body: {
    row_version: number;
    form_data: Answers;
    institution_id: string | null;
    prior_award_reference?: string | null;
  },
) => api.put<ApplicationDetail>(`/applications/${id}`, body);
export const deleteApplication = (id: string) => api.delete<void>(`/applications/${id}`);
export const submitApplication = (id: string, rowVersion: number) =>
  api.post<ApplicationDetail>(`/applications/${id}/submit`, {
    row_version: rowVersion,
    declaration_accepted: true,
  });
export const withdrawApplication = (id: string, rowVersion: number, reason: string) =>
  api.post<ApplicationDetail>(`/applications/${id}/withdraw`, {
    row_version: rowVersion,
    reason: reason.trim() || null,
  });

export const uploadDocument = (id: string, slotKey: string, file: File) => {
  const body = new FormData();
  body.append('slot_key', slotKey);
  body.append('file', file);
  return api.post<ApplicationDetail>(`/applications/${id}/documents`, body);
};
export const deleteDocument = (documentId: string) =>
  api.delete<ApplicationDetail>(`/documents/${documentId}`);
export const openDocument = (documentId: string) =>
  api.get<Blob>(`/documents/${documentId}/file`, { asBlob: true });

export const listNotifications = (page: number) =>
  api.get<NotificationPage>(`/notifications?page=${page}`);
export const markNotificationRead = (id: string) =>
  api.post<NotificationItem>(`/notifications/${id}/read`);
export const markAllNotificationsRead = () => api.post<void>('/notifications/read-all');
