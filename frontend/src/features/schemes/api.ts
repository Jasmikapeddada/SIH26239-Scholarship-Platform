/** Typed API helpers for scheme catalogue, discovery and admin configuration (Phase 4). */

import { api } from '../../api/client';
import type {
  AdminScheme,
  AdminSchemeVersion,
  AdminRule,
  ApplicationType,
  BenefitComponentRow,
  DocumentChecklistResponse,
  DocumentRequirementRow,
  FormFieldRow,
  Paginated,
  PublicMeta,
  PublicSchemeDetail,
  PublicSchemeSummary,
  SchemeConfigResponse,
  SchemeStatus,
  SchemeVersionSummary,
  WorkflowOut,
} from '../../api/types';

export const SCHEME_PAGE_SIZE = 100;

function withQuery(path: string, params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

/* ------------------------------------------------------------------------------------------
 * Public catalogue and metadata
 * ---------------------------------------------------------------------------------------- */

export function listPublicSchemes(pageSize = SCHEME_PAGE_SIZE) {
  return api.get<Paginated<PublicSchemeSummary>>(
    withQuery('/public/schemes', { page: 1, page_size: pageSize }),
  );
}

export function getPublicScheme(code: string) {
  return api.get<PublicSchemeDetail>(`/public/schemes/${encodeURIComponent(code)}`);
}

export function getPublicMeta() {
  return api.get<PublicMeta>('/public/meta');
}

/* ------------------------------------------------------------------------------------------
 * Authenticated discovery
 * ---------------------------------------------------------------------------------------- */

export interface SchemeQuery {
  academic_year?: string;
  application_type?: ApplicationType;
}

export function getSchemeConfig(code: string, query: SchemeQuery = {}) {
  return api.get<SchemeConfigResponse>(
    withQuery(`/schemes/${encodeURIComponent(code)}/config`, {
      academic_year: query.academic_year,
      application_type: query.application_type,
    }),
  );
}

export function getDocumentChecklist(code: string, query: SchemeQuery = {}) {
  return api.get<DocumentChecklistResponse>(
    withQuery(`/schemes/${encodeURIComponent(code)}/document-checklist`, {
      academic_year: query.academic_year,
      application_type: query.application_type,
    }),
  );
}

/* ------------------------------------------------------------------------------------------
 * Admin: scheme catalogue and versions
 * ---------------------------------------------------------------------------------------- */

export interface AdminSchemeListParams {
  status?: SchemeStatus;
  pageSize?: number;
}

export function listAdminSchemes(params: AdminSchemeListParams = {}) {
  return api.get<Paginated<AdminScheme>>(
    withQuery('/admin/schemes', {
      page: 1,
      page_size: params.pageSize ?? SCHEME_PAGE_SIZE,
      status: params.status,
    }),
  );
}

export function createAdminScheme(payload: Record<string, unknown>) {
  return api.post<AdminScheme>('/admin/schemes', payload);
}

export function updateAdminScheme(schemeId: string, payload: Record<string, unknown>) {
  return api.patch<AdminScheme>(`/admin/schemes/${encodeURIComponent(schemeId)}`, payload);
}

export function listSchemeVersions(schemeId: string) {
  return api.get<Paginated<SchemeVersionSummary>>(
    withQuery(`/admin/schemes/${encodeURIComponent(schemeId)}/versions`, {
      page: 1,
      page_size: SCHEME_PAGE_SIZE,
    }),
  );
}

export function createSchemeVersion(schemeId: string, payload: Record<string, unknown>) {
  return api.post<AdminSchemeVersion>(
    `/admin/schemes/${encodeURIComponent(schemeId)}/versions`,
    payload,
  );
}

export function getSchemeVersion(versionId: string) {
  return api.get<AdminSchemeVersion>(`/admin/scheme-versions/${encodeURIComponent(versionId)}`);
}

export function updateSchemeVersion(versionId: string, payload: Record<string, unknown>) {
  return api.patch<AdminSchemeVersion>(
    `/admin/scheme-versions/${encodeURIComponent(versionId)}`,
    payload,
  );
}

export function activateSchemeVersion(versionId: string) {
  return api.post<AdminSchemeVersion>(
    `/admin/scheme-versions/${encodeURIComponent(versionId)}/activate`,
  );
}

export function retireSchemeVersion(versionId: string) {
  return api.post<AdminSchemeVersion>(
    `/admin/scheme-versions/${encodeURIComponent(versionId)}/retire`,
  );
}

/* ------------------------------------------------------------------------------------------
 * Admin: configuration rows and workflow (draft-only on the server)
 * ---------------------------------------------------------------------------------------- */

export interface VersionScopedResource {
  collection: 'rules' | 'form-fields' | 'document-requirements' | 'benefit-components';
  item: 'rules' | 'form-fields' | 'document-requirements' | 'benefit-components';
}

export const RESOURCES = {
  rules: { collection: 'rules', item: 'rules' } as VersionScopedResource,
  formFields: { collection: 'form-fields', item: 'form-fields' } as VersionScopedResource,
  documents: {
    collection: 'document-requirements',
    item: 'document-requirements',
  } as VersionScopedResource,
  benefits: { collection: 'benefit-components', item: 'benefit-components' } as VersionScopedResource,
};

export type ConfigRow = AdminRule | FormFieldRow | DocumentRequirementRow | BenefitComponentRow;

export function createConfigRow(
  resource: VersionScopedResource,
  versionId: string,
  payload: Record<string, unknown>,
) {
  return api.post<ConfigRow>(
    `/admin/scheme-versions/${encodeURIComponent(versionId)}/${resource.collection}`,
    payload,
  );
}

export function updateConfigRow(
  resource: VersionScopedResource,
  rowId: string,
  payload: Record<string, unknown>,
) {
  return api.patch<ConfigRow>(
    `/admin/${resource.item}/${encodeURIComponent(rowId)}`,
    payload,
  );
}

export function deactivateConfigRow(resource: VersionScopedResource, rowId: string) {
  return api.delete<ConfigRow>(`/admin/${resource.item}/${encodeURIComponent(rowId)}`);
}

export function getWorkflow(versionId: string) {
  return api.get<WorkflowOut>(`/admin/scheme-versions/${encodeURIComponent(versionId)}/workflow`);
}

export function replaceWorkflow(versionId: string, payload: Record<string, unknown>) {
  return api.put<WorkflowOut>(
    `/admin/scheme-versions/${encodeURIComponent(versionId)}/workflow`,
    payload,
  );
}
