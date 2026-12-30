import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { resetAuthState } from '../../api/client';
import type {
  AdminRule,
  AdminSchemeVersion,
  Paginated,
  PublicSchemeSummary,
  WorkflowOut,
  WorkflowStageRow,
  WorkflowTransitionRow,
} from '../../api/types';
import App from '../../app/App';
import { ADMIN_ME, STUDENT_ME, authFor, unauthenticatedRefresh } from '../../test/authFixtures';
import {
  errorResponse,
  jsonResponse,
  mockFetch,
  type MockHandler,
  type RecordedRequest,
} from '../../test/mockApi';
import {
  DRAFT_RULE_ID,
  DRAFT_VERSION_ID,
  PRE_MATRIC_ID,
  PRE_MATRIC_VERSION_ID,
  PUBLIC_META,
  PUBLIC_SCHEMES,
  RESEARCH_PENDING_NOTE,
  activeVersion,
  adminSchemesFixture,
  draftVersion,
  draftWorkflow,
  pendingPublicDetail,
  preMatricConfig,
  preMatricPublicDetail,
  retiredVersion,
} from '../../test/schemeFixtures';

beforeEach(() => {
  resetAuthState();
  window.history.pushState({}, '', '/');
});

afterEach(() => {
  vi.restoreAllMocks();
  resetAuthState();
});

function paginated<T>(items: T[]): Paginated<T> {
  return { items, total: items.length, page: 1, page_size: 100, pages: 1 };
}

function studentHandler(inner: MockHandler): MockHandler {
  return (request) => {
    if (request.path === '/auth/refresh') return jsonResponse(authFor(STUDENT_ME, 'boot-access-token'));
    if (request.method === 'GET' && request.path === '/auth/me') return jsonResponse(STUDENT_ME);
    return inner(request);
  };
}

function adminHandler(inner: MockHandler): MockHandler {
  return (request) => {
    if (request.path === '/auth/refresh') return jsonResponse(authFor(ADMIN_ME, 'admin-token'));
    if (request.method === 'GET' && request.path === '/auth/me') return jsonResponse(ADMIN_ME);
    return inner(request);
  };
}

function publicCatalogueHandler(inner?: MockHandler): MockHandler {
  return (request) => {
    if (request.path === '/auth/refresh') return unauthenticatedRefresh();
    if (inner) {
      const handled = inner(request);
      if (handled) return handled;
    }
    if (
      request.method === 'GET' &&
      (request.path === '/public/schemes' || request.path.startsWith('/public/schemes?'))
    ) {
      return jsonResponse(paginated<PublicSchemeSummary>(PUBLIC_SCHEMES));
    }
    return undefined;
  };
}

function queryParam(request: RecordedRequest, key: string): string | null {
  return new URL(request.url, 'http://localhost').searchParams.get(key);
}

/* --------------------------------------------------------------------------------------- */
/* Public catalogue and detail                                                              */
/* --------------------------------------------------------------------------------------- */

describe('public scheme catalogue and detail', () => {
  it('lists active and research-pending schemes without opening pending entries', async () => {
    window.history.pushState({}, '', '/schemes');
    const { requests } = mockFetch(publicCatalogueHandler());
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /scholarship schemes/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole('heading', {
        level: 2,
        name: /pre-matric scholarship for st students/i,
      }),
    ).toBeInTheDocument();

    const activeLink = screen.getByRole('link', {
      name: /view scheme details for pre-matric scholarship for st students/i,
    });
    expect(activeLink).toHaveAttribute('href', '/schemes/MOTA_PRE_MATRIC_ST');
    expect(
      screen.getByText(/pre-matric scholarship guidelines \(fixture\) \(2022-10-17\)/i),
    ).toBeInTheDocument();

    expect(screen.getAllByText(/research pending — not open for applications/i)).toHaveLength(2);
    expect(screen.getAllByText(RESEARCH_PENDING_NOTE)).toHaveLength(2);
    const pendingLink = screen.getByRole('link', {
      name: /read the research note for top class education scheme for st students/i,
    });
    expect(pendingLink).toHaveAttribute('href', '/schemes/MOTA_TOP_CLASS_ST');
    expect(screen.queryByText(/start application/i)).not.toBeInTheDocument();

    expect(
      requests.some((request) => request.path === '/public/schemes?page=1&page_size=100'),
    ).toBe(true);
  });

  it('shows an error state with a retry when the catalogue request fails', async () => {
    window.history.pushState({}, '', '/schemes');
    let failing = true;
    mockFetch(
      publicCatalogueHandler((request) => {
        if (request.path.startsWith('/public/schemes') && failing) {
          return errorResponse(503, 'SERVICE_UNAVAILABLE', 'Catalogue temporarily unavailable.');
        }
        return undefined;
      }),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByText('The scheme catalogue could not be loaded')).toBeInTheDocument();
    expect(screen.getByText('Catalogue temporarily unavailable.')).toBeInTheDocument();

    failing = false;
    await user.click(screen.getByRole('button', { name: /try again/i }));
    expect(
      await screen.findByRole('heading', {
        level: 2,
        name: /post-matric scholarship for st students/i,
      }),
    ).toBeInTheDocument();
  });

  it('renders an active scheme detail with eligibility, benefits, documents and workflow', async () => {
    window.history.pushState({}, '', '/schemes/MOTA_PRE_MATRIC_ST');
    mockFetch(
      publicCatalogueHandler((request) => {
        if (request.method === 'GET' && request.path === '/public/schemes/MOTA_PRE_MATRIC_ST') {
          return jsonResponse(preMatricPublicDetail());
        }
        return undefined;
      }),
    );
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /pre-matric scholarship for st students/i,
      }),
    ).toBeInTheDocument();

    const guidelineLink = screen.getByRole('link', { name: /open guideline source/i });
    expect(guidelineLink).toHaveAttribute('href', 'https://example.test/guidelines/pre-matric.pdf');
    expect(screen.getByText(/subject to verification against current official notifications/i)).toBeInTheDocument();

    expect(screen.getByRole('heading', { name: /eligibility rules \(2\)/i })).toBeInTheDocument();
    expect(screen.getByText('Applicant belongs to a Scheduled Tribe')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /renewal rules \(1\)/i })).toBeInTheDocument();
    expect(screen.getByText('Previous application record present')).toBeInTheDocument();

    expect(screen.getByText('Day scholar scholarship')).toBeInTheDocument();
    expect(screen.getByText('₹225')).toBeInTheDocument();
    expect(screen.getByText(/reference only — not added to totals/i)).toBeInTheDocument();

    expect(screen.getByRole('heading', { name: /fresh applications \(1\)/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /renewal applications \(1\)/i })).toBeInTheDocument();
    expect(screen.getByText('ST certificate')).toBeInTheDocument();
    expect(screen.getByText('Previous year receipt')).toBeInTheDocument();

    expect(screen.getByText('Institution review')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /student sign in to explore/i })).toHaveAttribute(
      'href',
      '/login/student',
    );
  });

  it('shows only the research-pending notice for pending schemes and no application call to action', async () => {
    window.history.pushState({}, '', '/schemes/MOTA_TOP_CLASS_ST');
    mockFetch(
      publicCatalogueHandler((request) => {
        if (request.method === 'GET' && request.path === '/public/schemes/MOTA_TOP_CLASS_ST') {
          return jsonResponse(pendingPublicDetail());
        }
        return undefined;
      }),
    );
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /top class education scheme for st students/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText('Research pending — not open for applications')).toBeInTheDocument();
    expect(screen.getByText(RESEARCH_PENDING_NOTE)).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: /eligibility summary/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: /benefits/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /student sign in/i })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: /back to the scheme catalogue/i })).toHaveAttribute(
      'href',
      '/schemes',
    );
  });

  it('shows a not-found notice for an unknown scheme code', async () => {
    window.history.pushState({}, '', '/schemes/DOES_NOT_EXIST');
    mockFetch(publicCatalogueHandler());
    render(<App />);

    expect(await screen.findByText('Scheme details unavailable')).toBeInTheDocument();
    expect(screen.getByText(/unmocked request: get \/public\/schemes\/does_not_exist/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /back to the scheme catalogue/i })).toHaveAttribute(
      'href',
      '/schemes',
    );
  });
});

/* --------------------------------------------------------------------------------------- */
/* Student discovery                                                                        */
/* --------------------------------------------------------------------------------------- */

describe('student scheme discovery', () => {
  it('shows active schemes as actionable and keeps pending schemes non-actionable', async () => {
    window.history.pushState({}, '', '/student/schemes');
    mockFetch(studentHandler(publicCatalogueHandler()));
    render(<App />);

    expect(await screen.findByRole('heading', { level: 1, name: /^schemes$/i })).toBeInTheDocument();
    expect(
      await screen.findByRole('link', {
        name: /view scheme details for pre-matric scholarship for st students/i,
      }),
    ).toHaveAttribute('href', '/student/schemes/MOTA_PRE_MATRIC_ST');
    expect(screen.getByRole('navigation', { name: /student portal navigation/i })).toBeInTheDocument();
    expect(screen.getAllByText(/research pending — not open for applications/i)).toHaveLength(2);
    expect(screen.getAllByText(RESEARCH_PENDING_NOTE)).toHaveLength(2);
    expect(
      screen.queryByRole('link', { name: /research note for top class education scheme/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole('link', { name: /top class education scheme for st students/i }),
    ).not.toBeInTheDocument();
  });

  it('loads the active config, switches application type and sends the bearer token', async () => {
    window.history.pushState({}, '', '/student/schemes/MOTA_PRE_MATRIC_ST');
    const { requests } = mockFetch(
      studentHandler((request) => {
        if (request.method === 'GET' && request.path === '/public/schemes/MOTA_PRE_MATRIC_ST') {
          return jsonResponse(preMatricPublicDetail());
        }
        if (request.method === 'GET' && request.path === '/public/meta') {
          return jsonResponse(PUBLIC_META);
        }
        if (request.method === 'GET' && request.path.startsWith('/schemes/MOTA_PRE_MATRIC_ST/config')) {
          const type = queryParam(request, 'application_type') === 'renewal' ? 'renewal' : 'fresh';
          const year = queryParam(request, 'academic_year') ?? '2025-26';
          return jsonResponse(preMatricConfig(type, year));
        }
        return undefined;
      }),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /pre-matric scholarship for st students/i,
      }),
    ).toBeInTheDocument();

    expect(await screen.findByText('Student name')).toBeInTheDocument();
    expect(screen.getByText('Annual family income')).toBeInTheDocument();
    expect(screen.getByText('Eligibility rules (2)')).toBeInTheDocument();
    expect(screen.getByText('Renewal rules (1)')).toBeInTheDocument();
    expect(screen.getByText('ST certificate')).toBeInTheDocument();
    expect(screen.getByText('Day scholar scholarship')).toBeInTheDocument();
    expect(screen.getByText('Institution review')).toBeInTheDocument();
    expect(screen.getByText(/information only — not an eligibility decision/i)).toBeInTheDocument();

    const freshConfigCalls = requests.filter(
      (request) => request.path.startsWith('/schemes/MOTA_PRE_MATRIC_ST/config'),
    );
    expect(freshConfigCalls).toHaveLength(1);
    expect(queryParam(freshConfigCalls[0], 'application_type')).toBe('fresh');
    expect(queryParam(freshConfigCalls[0], 'academic_year')).toBe('2025-26');
    expect(freshConfigCalls[0].headers.get('Authorization')).toBe('Bearer boot-access-token');

    await user.click(screen.getByRole('button', { name: /renewal application/i }));

    expect(await screen.findByText('Renewal academic year')).toBeInTheDocument();
    expect(screen.getByText('Previous year receipt')).toBeInTheDocument();
    expect(screen.queryByText('Annual family income')).not.toBeInTheDocument();
    const configCalls = requests.filter((request) =>
      request.path.startsWith('/schemes/MOTA_PRE_MATRIC_ST/config'),
    );
    expect(configCalls).toHaveLength(2);
    expect(queryParam(configCalls[1], 'application_type')).toBe('renewal');
  });

  it('does not fetch a configuration for research-pending schemes', async () => {
    window.history.pushState({}, '', '/student/schemes/MOTA_TOP_CLASS_ST');
    const { requests } = mockFetch(
      studentHandler((request) => {
        if (request.method === 'GET' && request.path === '/public/schemes/MOTA_TOP_CLASS_ST') {
          return jsonResponse(pendingPublicDetail());
        }
        if (request.method === 'GET' && request.path === '/public/meta') {
          return jsonResponse(PUBLIC_META);
        }
        return undefined;
      }),
    );
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /top class education scheme for st students/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText(RESEARCH_PENDING_NOTE)).toBeInTheDocument();
    expect(screen.getByText(/no eligibility rules, form fields, benefit rates or document checklist/i)).toBeInTheDocument();
    expect(requests.filter((request) => request.path.includes('/config'))).toHaveLength(0);
  });

  it('surfaces SCHEME_NOT_OPEN when a scheme is not open for the requested configuration', async () => {
    window.history.pushState({}, '', '/student/schemes/MOTA_PRE_MATRIC_ST');
    mockFetch(
      studentHandler((request) => {
        if (request.method === 'GET' && request.path === '/public/schemes/MOTA_PRE_MATRIC_ST') {
          return jsonResponse(preMatricPublicDetail());
        }
        if (request.method === 'GET' && request.path === '/public/meta') {
          return jsonResponse(PUBLIC_META);
        }
        if (request.path.startsWith('/schemes/MOTA_PRE_MATRIC_ST/config')) {
          return errorResponse(409, 'SCHEME_NOT_OPEN', 'Scheme is not open for applications.');
        }
        return undefined;
      }),
    );
    render(<App />);

    expect(await screen.findByText('Configuration unavailable')).toBeInTheDocument();
    expect(screen.getByText('Scheme is not open for applications.')).toBeInTheDocument();
  });
});

/* --------------------------------------------------------------------------------------- */
/* Admin catalogue                                                                          */
/* --------------------------------------------------------------------------------------- */

describe('admin scheme catalogue', () => {
  it('lists catalogue entries with status and manage links for administrators', async () => {
    window.history.pushState({}, '', '/admin/schemes');
    const { requests } = mockFetch(
      adminHandler((request) => {
        if (request.method === 'GET' && request.path === '/admin/schemes?page=1&page_size=100') {
          return jsonResponse(paginated(adminSchemesFixture()));
        }
        return undefined;
      }),
    );
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /scheme catalogue/i }),
    ).toBeInTheDocument();
    const preMatricRow = (await screen.findByText('MOTA_PRE_MATRIC_ST')).closest('tr');
    expect(preMatricRow).not.toBeNull();
    expect(within(preMatricRow as HTMLElement).getByText('Active')).toBeInTheDocument();
    expect(
      within(preMatricRow as HTMLElement).getByRole('link', {
        name: /manage pre-matric scholarship for st students/i,
      }),
    ).toHaveAttribute('href', `/admin/schemes/${PRE_MATRIC_ID}`);

    const topClassRow = screen.getByText('MOTA_TOP_CLASS_ST').closest('tr') as HTMLElement;
    expect(within(topClassRow).getByText('Research pending')).toBeInTheDocument();
    expect(within(topClassRow).getByText(/0 total/i)).toBeInTheDocument();

    const adminRequest = requests.find(
      (request) => request.path === '/admin/schemes?page=1&page_size=100',
    );
    expect(adminRequest?.headers.get('Authorization')).toBe('Bearer admin-token');
  });

  it('lets an administrator create a draft cloned from an existing version', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}`);
    const { requests } = mockFetch(
      adminHandler((request) => {
        if (request.method === 'GET' && request.path === '/admin/schemes?page=1&page_size=100') {
          return jsonResponse(paginated(adminSchemesFixture()));
        }
        if (
          request.method === 'POST' &&
          request.path === `/admin/schemes/${PRE_MATRIC_ID}/versions`
        ) {
          return jsonResponse(draftVersion(), 201);
        }
        if (
          request.method === 'GET' &&
          request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}`
        ) {
          return jsonResponse(draftVersion());
        }
        return undefined;
      }),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /pre-matric scholarship for st students/i,
      }),
    ).toBeInTheDocument();
    const activeVersionLink = await screen.findByRole('link', {
      name: /view 2025-26 · pre-matric-2025-26-v1/i,
    });
    expect(activeVersionLink).toHaveAttribute(
      'href',
      `/admin/schemes/${PRE_MATRIC_ID}/versions/${PRE_MATRIC_VERSION_ID}`,
    );

    await user.click(screen.getByRole('button', { name: /create draft version/i }));
    const dialog = await screen.findByRole('dialog');
    expect(
      within(dialog).getByRole('heading', { name: /create draft version — MOTA_PRE_MATRIC_ST/i }),
    ).toBeInTheDocument();

    await user.click(within(dialog).getByRole('button', { name: /^create draft$/i }));
    expect(
      await within(dialog).findByText(/academic year must use the format yyyy-yy/i),
    ).toBeInTheDocument();
    expect(requests.some((request) => request.method === 'POST' && request.path.endsWith('/versions'))).toBe(false);

    const yearInput = within(dialog).getByLabelText(/^academic year/i) as HTMLInputElement;
    const labelInput = within(dialog).getByLabelText(/^version label/i) as HTMLInputElement;
    await user.type(yearInput, '2026-27');
    await user.type(labelInput, 'v1');
    await user.click(within(dialog).getByRole('button', { name: /^create draft$/i }));

    expect(
      await screen.findByRole('heading', { level: 1, name: /2026-27 · v1/i }),
    ).toBeInTheDocument();

    const create = requests.find(
      (request) =>
        request.method === 'POST' && request.path === `/admin/schemes/${PRE_MATRIC_ID}/versions`,
    );
    expect(create?.body).toEqual({
      academic_year: '2026-27',
      version_label: 'v1',
      clone_from_version_id: PRE_MATRIC_VERSION_ID,
    });
    expect(await screen.findByText('Draft — editable')).toBeInTheDocument();
  });
});

/* --------------------------------------------------------------------------------------- */
/* Admin version workspace                                                                  */
/* --------------------------------------------------------------------------------------- */

function serveDraft(
  getVersion: () => AdminSchemeVersion,
  extra?: (request: RecordedRequest) => Response | undefined,
): MockHandler {
  return adminHandler((request) => {
    if (request.method === 'GET' && request.path === '/admin/schemes?page=1&page_size=100') {
      return jsonResponse(paginated(adminSchemesFixture()));
    }
    if (request.method === 'GET' && request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}`) {
      return jsonResponse(getVersion());
    }
    return extra?.(request);
  });
}

describe('admin scheme version workspace', () => {
  it('edits a draft rule through the JSON editor and toggles it inactive and active again', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}/versions/${DRAFT_VERSION_ID}`);
    let version = draftVersion();
    const rulePath = `/admin/rules/${DRAFT_RULE_ID}`;
    const { requests } = mockFetch(
      serveDraft(
        () => version,
        (request) => {
          if (request.method === 'PATCH' && request.path === rulePath) {
            const rule = version.rules.find((item) => item.id === DRAFT_RULE_ID) as AdminRule;
            const updated = { ...rule, ...(request.body as Partial<AdminRule>) };
            version = {
              ...version,
              rules: version.rules.map((item) => (item.id === DRAFT_RULE_ID ? updated : item)),
            };
            return jsonResponse(updated);
          }
          if (request.method === 'DELETE' && request.path === rulePath) {
            const rule = version.rules.find((item) => item.id === DRAFT_RULE_ID) as AdminRule;
            const updated = { ...rule, is_active: false };
            version = {
              ...version,
              rules: version.rules.map((item) => (item.id === DRAFT_RULE_ID ? updated : item)),
            };
            return jsonResponse(updated);
          }
          return undefined;
        },
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /2026-27 · v1/i }),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('tab', { name: /rules/i }));

    expect(await screen.findByText('PM001')).toBeInTheDocument();
    expect(screen.getByText('PMR001')).toBeInTheDocument();
    expect(screen.getByText('Applicant belongs to a Scheduled Tribe')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /edit rule pm001/i }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByRole('heading', { name: /edit rule pm001/i })).toBeInTheDocument();
    const textarea = within(dialog).getByLabelText(/json payload/i) as HTMLTextAreaElement;
    const payload = JSON.parse(textarea.value) as Record<string, unknown>;
    expect(payload.rule_code).toBe('PM001');
    expect(payload.id).toBeUndefined();
    fireEvent.change(textarea, {
      target: { value: JSON.stringify({ ...payload, name: 'Updated rule name' }, null, 2) },
    });
    await user.click(within(dialog).getByRole('button', { name: /save rule/i }));

    await waitFor(() => {
      expect(
        requests.some((request) => request.method === 'PATCH' && request.path === rulePath),
      ).toBe(true);
    });
    const patch = requests.find(
      (request) => request.method === 'PATCH' && request.path === rulePath,
    );
    expect((patch?.body as Record<string, unknown>).name).toBe('Updated rule name');
    expect((patch?.body as Record<string, unknown>).operator).toBe('equals');
    expect(await screen.findByText('Updated rule name')).toBeInTheDocument();
    expect(await screen.findByText('Configuration row saved.')).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /deactivate rule pm001/i }));
    await waitFor(() => {
      expect(
        requests.some((request) => request.method === 'DELETE' && request.path === rulePath),
      ).toBe(true);
    });
    const reactivate = await screen.findByRole('button', { name: /reactivate rule pm001/i });
    expect(screen.getByText('Rule PM001 deactivated.')).toBeInTheDocument();

    await user.click(reactivate);
    await waitFor(() => {
      expect(
        requests.some(
          (request) =>
            request.method === 'PATCH' &&
            request.path === rulePath &&
            JSON.stringify(request.body) === JSON.stringify({ is_active: true }),
        ),
      ).toBe(true);
    });
    expect(await screen.findByRole('button', { name: /deactivate rule pm001/i })).toBeInTheDocument();
    expect(screen.getByText('Rule PM001 reactivated.')).toBeInTheDocument();
  });

  it('edits draft version details and replaces the workflow, then shows all configuration tabs', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}/versions/${DRAFT_VERSION_ID}`);
    let version = draftVersion();
    const { requests } = mockFetch(
      serveDraft(
        () => version,
        (request) => {
          if (
            request.method === 'PATCH' &&
            request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}`
          ) {
            version = { ...version, ...(request.body as Partial<AdminSchemeVersion>) };
            return jsonResponse(version);
          }
          if (
            request.method === 'PUT' &&
            request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}/workflow`
          ) {
            const body = request.body as Record<string, unknown>;
            const base = draftWorkflow(DRAFT_VERSION_ID);
            const workflow: WorkflowOut = {
              ...base,
              version_label: String(body.version_label ?? base.version_label),
              status: String(body.status ?? base.status),
              notes: (body.notes as string | null) ?? null,
              stages: (body.stages as Array<Record<string, unknown>>).map((stage, index) => ({
                ...(stage as unknown as WorkflowStageRow),
                id: base.stages[index]?.id ?? `00000000-0000-4000-8000-0000000009${index}`,
              })),
              transitions: (body.transitions as Array<Record<string, unknown>>).map(
                (transition, index) => ({
                  ...(transition as unknown as WorkflowTransitionRow),
                  id: base.transitions[index]?.id ?? `00000000-0000-4000-8000-0000000008${index}`,
                  is_active: true,
                }),
              ),
            };
            version = {
              ...version,
              workflow,
              counts: { ...version.counts, workflow_stages: workflow.stages.length },
            };
            return jsonResponse(workflow);
          }
          return undefined;
        },
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /2026-27 · v1/i }),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /version details/i })).toBeInTheDocument();
    expect(screen.getByText('Draft fixture notes.')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /edit draft details/i }));
    const detailsDialog = await screen.findByRole('dialog');
    fireEvent.change(within(detailsDialog).getByLabelText(/^source notes/i), {
      target: { value: 'Updated draft notes.' },
    });
    await user.click(
      within(detailsDialog).getByRole('button', { name: /save version details/i }),
    );

    await waitFor(() => {
      expect(
        requests.some(
          (request) =>
            request.method === 'PATCH' &&
            request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}`,
        ),
      ).toBe(true);
    });
    const patch = requests.find(
      (request) =>
        request.method === 'PATCH' && request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}`,
    );
    expect(patch?.body).toMatchObject({
      guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
      guideline_date: '2022-10-17',
      guideline_url: 'https://example.test/guidelines/pre-matric.pdf',
      source_notes: 'Updated draft notes.',
      effective_from: '2026-04-01',
      effective_to: null,
    });
    expect(await screen.findByText('Updated draft notes.')).toBeInTheDocument();
    expect(await screen.findByText('Draft version details saved.')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /form fields/i }));
    expect(screen.getByText('form.student_name')).toBeInTheDocument();
    expect(screen.getByText('form.renewal_year')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /documents/i }));
    expect(screen.getByText('st_certificate')).toBeInTheDocument();
    expect(screen.getByText('previous_receipt')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /benefits/i }));
    expect(screen.getByText('pm_day_scholarship')).toBeInTheDocument();
    expect(screen.getByText('Included in simulated total')).toBeInTheDocument();
    expect(screen.getByText('Reference only — not added to total')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /workflow/i }));
    expect(screen.getByRole('heading', { name: /stages \(2\)/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /transitions \(1\)/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /edit workflow \(json\)/i }));
    const workflowDialog = await screen.findByRole('dialog');
    const textarea = within(workflowDialog).getByLabelText(/json payload/i) as HTMLTextAreaElement;
    const workflowPayload = JSON.parse(textarea.value) as Record<string, unknown>;
    expect(workflowPayload.stages).toHaveLength(2);
    expect(workflowPayload.transitions).toHaveLength(1);
    fireEvent.change(textarea, {
      target: {
        value: JSON.stringify({ ...workflowPayload, notes: 'Updated workflow notes.' }, null, 2),
      },
    });
    await user.click(within(workflowDialog).getByRole('button', { name: /replace workflow/i }));

    await waitFor(() => {
      expect(
        requests.some(
          (request) =>
            request.method === 'PUT' &&
            request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}/workflow`,
        ),
      ).toBe(true);
    });
    const put = requests.find(
      (request) =>
        request.method === 'PUT' &&
        request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}/workflow`,
    );
    expect(put?.body).toMatchObject({ notes: 'Updated workflow notes.' });
    expect((put?.body as { stages: unknown[] }).stages).toHaveLength(2);
    expect((put?.body as { transitions: unknown[] }).transitions).toHaveLength(1);
    expect(await screen.findByText('Workflow replaced on this draft version.')).toBeInTheDocument();
  });

  it('lists activation validation errors from the server and activates once validation passes', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}/versions/${DRAFT_VERSION_ID}`);
    let version = draftVersion();
    let attempts = 0;
    const { requests } = mockFetch(
      serveDraft(
        () => version,
        (request) => {
          if (
            request.method === 'POST' &&
            request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}/activate`
          ) {
            attempts += 1;
            if (attempts === 1) {
              return errorResponse(422, 'VALIDATION_ERROR', 'Scheme version failed validation.', [
                { field: 'workflow', issue: "workflow must define terminal stage 'rejected'" },
                { field: 'rules', issue: 'at least one active rule is required' },
              ]);
            }
            version = {
              ...version,
              status: 'active',
              activated_at: '2026-02-01T10:00:00Z',
            };
            return jsonResponse(version);
          }
          return undefined;
        },
      ),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /2026-27 · v1/i }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^activate version$/i }));
    let dialog = await screen.findByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: /^activate version$/i }));

    expect(await screen.findByText('Activation blocked')).toBeInTheDocument();
    expect(screen.getByText(/Scheme version failed validation\./)).toBeInTheDocument();
    expect(screen.getByText(/workflow must define terminal stage 'rejected'/)).toBeInTheDocument();
    expect(screen.getByText(/at least one active rule is required/)).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByText('Draft — editable')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^activate version$/i }));
    dialog = await screen.findByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: /^activate version$/i }));

    expect(
      await screen.findByText(/Version 2026-27 · v1 is now active and published\./i),
    ).toBeInTheDocument();
    expect(await screen.findByText('Active — read-only snapshot')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /retire version/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^activate version$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /edit draft details/i })).not.toBeInTheDocument();
    expect(attempts).toBe(2);
    expect(
      requests.filter(
        (request) =>
          request.method === 'POST' &&
          request.path === `/admin/scheme-versions/${DRAFT_VERSION_ID}/activate`,
      ),
    ).toHaveLength(2);
  });

  it('keeps an active version read-only and retires it after explicit confirmation', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}/versions/${PRE_MATRIC_VERSION_ID}`);
    let version = activeVersion();
    const { requests } = mockFetch(
      adminHandler((request) => {
        if (request.method === 'GET' && request.path === '/admin/schemes?page=1&page_size=100') {
          return jsonResponse(paginated(adminSchemesFixture()));
        }
        if (
          request.method === 'GET' &&
          request.path === `/admin/scheme-versions/${PRE_MATRIC_VERSION_ID}`
        ) {
          return jsonResponse(version);
        }
        if (
          request.method === 'POST' &&
          request.path === `/admin/scheme-versions/${PRE_MATRIC_VERSION_ID}/retire`
        ) {
          version = { ...version, status: 'retired', retired_at: '2026-02-02T10:00:00Z' };
          return jsonResponse(version);
        }
        return undefined;
      }),
    );
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /2025-26 · pre-matric-2025-26-v1/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('Active — read-only snapshot')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /rules/i }));
    expect(await screen.findByText('PM001')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /add rule/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /edit rule pm001/i })).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /deactivate rule pm001/i }),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /workflow/i }));
    expect(screen.getByRole('button', { name: /edit workflow \(json\)/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /^retire version$/i }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByRole('heading', { name: /retire version/i })).toBeInTheDocument();
    expect(within(dialog).getByText(/cannot be edited or reactivated/i)).toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: /^retire version$/i }));

    expect(
      await screen.findByText(/Version 2025-26 · pre-matric-2025-26-v1 has been retired\./i),
    ).toBeInTheDocument();
    expect(await screen.findByText('Retired — read-only history')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /retire version/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /edit workflow \(json\)/i })).toBeDisabled();

    const retire = requests.find(
      (request) =>
        request.method === 'POST' &&
        request.path === `/admin/scheme-versions/${PRE_MATRIC_VERSION_ID}/retire`,
    );
    expect(retire).toBeDefined();
    expect(retire?.headers.get('Authorization')).toBe('Bearer admin-token');
  });

  it('shows read-only guidance for a retired version', async () => {
    window.history.pushState({}, '', `/admin/schemes/${PRE_MATRIC_ID}/versions/${DRAFT_VERSION_ID}`);
    const version = retiredVersion({ id: DRAFT_VERSION_ID, scheme_id: PRE_MATRIC_ID });
    mockFetch(serveDraft(() => version));
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /2024-25 · pre-matric-2024-25-v1/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('Retired — read-only history')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^activate version$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /retire version/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /edit draft details/i })).not.toBeInTheDocument();
  });
});
