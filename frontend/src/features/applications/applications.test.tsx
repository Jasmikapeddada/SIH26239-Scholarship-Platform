import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../../app/App';
import { resetAuthState } from '../../api/client';
import { authFor, STUDENT_ME, studentProfile } from '../../test/authFixtures';
import { errorResponse, jsonResponse, mockFetch, type MockHandler } from '../../test/mockApi';
import { formField, PUBLIC_META, PUBLIC_SCHEMES } from '../../test/schemeFixtures';
import type { ApplicationDetail, DocumentFile, DocumentSlot, Evaluation, ProfileData } from './api';

afterEach(() => {
  vi.restoreAllMocks();
  resetAuthState();
});

const ID = '00000000-0000-4000-8000-000000000900';
const SCHEME = 'MOTA_PRE_MATRIC_ST';
const PROFILE: ProfileData = { ...studentProfile(), full_name: 'Synthetic Student' };

const EVALUATION: Evaluation = {
  summary: 'conditions_not_met',
  evaluated_at: '2026-12-29T00:00:00Z',
  disclaimer: 'Preliminary check. Not a government decision.',
  results: [
    {
      rule_code: 'R1',
      name: 'ST category',
      outcome: 'PASS',
      checked_by: null,
      message: 'Category is ST.',
      field_key: 'profile.category',
      source_reference: null,
    },
    {
      rule_code: 'R2',
      name: 'Family income',
      outcome: 'FAIL',
      checked_by: null,
      message: 'Income is above the limit.',
      field_key: 'derived.family_income_total',
      source_reference: 'Guideline 3.2',
    },
    {
      rule_code: 'R3',
      name: 'Notified tribe',
      outcome: 'MANUAL_REVIEW',
      checked_by: 'officer',
      message: 'An officer checks this.',
      field_key: 'derived.tribe',
      source_reference: null,
    },
  ],
};

const FILE: DocumentFile = {
  id: 'd1',
  version_no: 1,
  filename: 'income.png',
  mime_type: 'image/png',
  size_bytes: 20480,
  uploaded_at: '2026-12-29T00:00:00Z',
  carried_forward: false,
};

function slot(overrides: Partial<DocumentSlot> = {}): DocumentSlot {
  return {
    slot_key: 'a',
    label: 'Income certificate',
    description: null,
    requirement_type: 'mandatory',
    needed: 'yes',
    accepted_formats: ['pdf', 'png'],
    max_size_mb: 1,
    is_identity: false,
    file: null,
    earlier_files: [],
    same_file_as: [],
    ...overrides,
  };
}

function application(overrides: Partial<ApplicationDetail> = {}): ApplicationDetail {
  return {
    id: ID,
    application_no: null,
    scheme: { code: SCHEME, name: 'Pre-Matric Scholarship', short_name: 'Pre-Matric ST' },
    academic_year: '2025-26',
    application_type: 'fresh',
    status: 'DRAFT',
    current_stage_label: null,
    ai_status: 'NOT_STARTED',
    submitted_at: null,
    created_at: '2026-12-29T00:00:00Z',
    updated_at: '2026-12-29T00:00:00Z',
    row_version: 0,
    revision_no: 0,
    version_label: 'v2',
    form_data: {},
    form_fields: [
      formField({ id: 'f1', field_key: 'form.private', label: 'Is it private?', input_type: 'checkbox' }),
      formField({
        id: 'f2',
        field_key: 'form.course',
        label: 'Type of course',
        input_type: 'select',
        options: [{ value: 'eng', label: 'Engineering' }],
        validation: { show_when: { fact: 'form.private', equals: true } },
      }),
    ],
    institution: null,
    prior_application_no: null,
    prior_award_reference: null,
    student: PROFILE,
    missing: [{ field: 'form.private', issue: 'Is it private?' }],
    documents: [
      slot(),
      slot({ slot_key: 'b', label: 'Disability certificate', requirement_type: 'conditional', needed: 'no' }),
    ],
    evaluation: EVALUATION,
    benefit_estimate: { simulated_total: 2250, lines: [] },
    timeline: [],
    can_edit: true,
    can_withdraw: false,
    disclaimer: 'Academic prototype.',
    ...overrides,
  };
}

const INSTITUTION = {
  id: 'i1',
  code: 'SYN-SCH-0001',
  name: 'Synthetic School',
  management_type: 'government',
  state_code: 'IN-AP',
  district: 'Fictional District',
};

function open(path: string, handler: MockHandler) {
  window.history.pushState({}, '', path);
  const mock = mockFetch((request) => {
    if (request.path === '/auth/refresh') return jsonResponse(authFor(STUDENT_ME));
    if (request.path === '/auth/me') return jsonResponse(STUDENT_ME);
    if (request.path.startsWith(`/schemes/${SCHEME}/institutions`)) return jsonResponse([INSTITUTION]);
    if (request.path.startsWith('/public/schemes')) {
      return jsonResponse({ items: PUBLIC_SCHEMES, total: 5, page: 1, page_size: 100, pages: 1 });
    }
    if (request.path === '/public/meta') return jsonResponse(PUBLIC_META);
    return handler(request);
  });
  render(<App />);
  return mock;
}

describe('check and apply', () => {
  it('offers only open schemes, explains the check and links to an existing application', async () => {
    const user = userEvent.setup();
    open('/student/apply', (request) => {
      if (request.path === '/students/me/eligibility-precheck') return jsonResponse(EVALUATION);
      if (request.path === '/applications') {
        return errorResponse(409, 'CONFLICT', 'You already have an application.', [
          { field: 'application_id', issue: ID },
        ]);
      }
      return undefined;
    });
    const scheme = await screen.findByLabelText('Scheme');
    expect(within(scheme).queryByText(/top class/i)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start application' })).toBeDisabled();
    await user.selectOptions(scheme, SCHEME);
    await user.click(screen.getByRole('button', { name: 'Check eligibility' }));

    expect(await screen.findByText(/you can still submit/i)).toBeInTheDocument();
    const names = screen.getAllByRole('listitem').map((item) => item.textContent ?? '');
    const order = ['Family income', 'Notified tribe', 'ST category'].map((name) =>
      names.findIndex((text) => text.includes(name)),
    );
    expect(order).toEqual([...order].sort((a, b) => a - b));

    await user.click(screen.getByRole('button', { name: 'Start application' }));
    expect(await screen.findByRole('link', { name: /open your existing application/i })).toHaveAttribute(
      'href',
      `/student/applications/${ID}`,
    );
  });
});

describe('draft application', () => {
  it('shows follow-up questions only when needed and saves before continuing', async () => {
    const user = userEvent.setup();
    const { requests } = open(`/student/applications/${ID}`, (request) => {
      if (request.method === 'PUT') {
        const body = request.body as { form_data: ApplicationDetail['form_data'] };
        return jsonResponse(application({ row_version: 1, form_data: body.form_data, missing: [] }));
      }
      if (request.path === `/applications/${ID}`) return jsonResponse(application());
      return undefined;
    });
    const question = await screen.findByRole('group', { name: /is it private/i });
    expect(screen.queryByLabelText(/type of course/i)).not.toBeInTheDocument();
    await user.click(within(question).getByLabelText('Yes'));
    await user.selectOptions(await screen.findByLabelText(/type of course/i), 'eng');
    await user.selectOptions(screen.getByLabelText(/where do you study/i), 'i1');
    expect(screen.getByText('You have unsaved changes.')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Save and continue' }));

    expect(await screen.findByText('Family income')).toBeInTheDocument();
    expect(requests.find((request) => request.method === 'PUT')?.body).toEqual({
      row_version: 0,
      form_data: { 'form.private': true, 'form.course': 'eng' },
      institution_id: 'i1',
    });
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByText('Income certificate')).toBeInTheDocument();
    expect(screen.queryByText('Disability certificate')).not.toBeInTheDocument();
  });

  it('keeps the answers on screen when saving fails', async () => {
    const user = userEvent.setup();
    open(`/student/applications/${ID}`, (request) => {
      if (request.method === 'PUT') {
        return errorResponse(409, 'STALE_VERSION', 'This application was changed in another window.');
      }
      return request.path === `/applications/${ID}` ? jsonResponse(application()) : undefined;
    });
    const question = await screen.findByRole('group', { name: /is it private/i });
    await user.click(within(question).getByLabelText('No'));
    await user.click(screen.getByRole('button', { name: 'Save draft' }));
    expect(await screen.findByText(/changed in another window/i)).toBeInTheDocument();
    expect(within(question).getByLabelText('No')).toBeChecked();
    expect(screen.getByRole('button', { name: 'Reload application' })).toBeInTheDocument();
  });

  it('needs complete answers and the declaration before submitting', async () => {
    const user = userEvent.setup();
    let missing = application().missing;
    open(`/student/applications/${ID}`, (request) => {
      if (request.path === `/applications/${ID}/submit`) {
        return jsonResponse(
          application({
            status: 'SUBMITTED',
            application_no: 'PRE-MATRIC-2025-26-000001',
            can_edit: false,
            can_withdraw: true,
            missing: [],
          }),
        );
      }
      return request.path === `/applications/${ID}` ? jsonResponse(application({ missing })) : undefined;
    });
    const toReview = async () => {
      await screen.findByRole('group', { name: /is it private/i });
      for (let index = 0; index < 3; index += 1) {
        await user.click(screen.getByRole('button', { name: 'Continue' }));
      }
    };
    await toReview();
    expect(screen.getByText('Complete these before submitting')).toBeInTheDocument();
    await user.click(screen.getByRole('checkbox'));
    expect(screen.getByRole('button', { name: 'Submit application' })).toBeDisabled();

    missing = [];
    await user.click(screen.getByRole('link', { name: /← my applications/i }));
    window.history.back();
    await toReview();
    const submit = screen.getByRole('button', { name: 'Submit application' });
    expect(submit).toBeDisabled();
    await user.click(screen.getByRole('checkbox'));
    await user.click(submit);
    expect(await screen.findByText('PRE-MATRIC-2025-26-000001')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Withdraw application' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Submit application' })).not.toBeInTheDocument();
  });
});

describe('documents', () => {
  const toDocuments = async (user: ReturnType<typeof userEvent.setup>) => {
    await screen.findByRole('group', { name: /is it private/i });
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
  };

  it('uploads, explains a refusal beside the document, opens and removes the file', async () => {
    const user = userEvent.setup();
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} }));
    let refuse = true;
    const { requests, spy } = open(`/student/applications/${ID}`, (request) => {
      if (request.path === `/applications/${ID}/documents`) {
        return refuse
          ? errorResponse(422, 'VALIDATION_ERROR', 'No.', [
              { field: 'file', issue: 'This file is damaged and cannot be opened.' },
            ])
          : jsonResponse(application({ documents: [slot({ file: FILE })] }), 201);
      }
      if (request.path === '/documents/d1/file') return new Response(new Blob(['x']), { status: 200 });
      if (request.path === '/documents/d1') return jsonResponse(application());
      return request.path === `/applications/${ID}` ? jsonResponse(application()) : undefined;
    });
    await toDocuments(user);
    expect(screen.getByText('Use made-up documents only')).toBeInTheDocument();
    const input = screen.getByLabelText('File for Income certificate');

    await user.upload(input, new File([new Uint8Array(1024 * 1024 + 1)], 'big.png'));
    expect(screen.getByRole('alert')).toHaveTextContent('larger than 1 MB');
    expect(requests.some((request) => request.method === 'POST' && request.path.endsWith('/documents'))).toBe(false);

    const picture = new File(['x'], 'income.png', { type: 'image/png' });
    await user.upload(input, picture);
    expect(await screen.findByRole('alert')).toHaveTextContent('damaged');
    refuse = false;
    await user.upload(input, picture);
    expect(await screen.findByText('Uploaded')).toBeInTheDocument();
    const sent = spy.mock.calls.filter(([url]) => String(url).endsWith('/documents')).at(-1)?.[1];
    expect((sent?.body as FormData).get('slot_key')).toBe('a');
    expect((sent?.body as FormData).get('file')).toBeInstanceOf(File);
    expect(new Headers(sent?.headers).has('Content-Type')).toBe(false);

    await user.click(screen.getByRole('button', { name: 'View Income certificate' }));
    expect(await screen.findByAltText('Uploaded file income.png')).toHaveAttribute('src', 'blob:x');
    expect(screen.getByRole('link', { name: 'Download' })).toHaveAttribute('download', 'income.png');
    await user.click(screen.getByRole('button', { name: 'Close' }));

    await user.click(screen.getByRole('button', { name: 'Remove Income certificate' }));
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Remove' }));
    expect(await screen.findByText('Needed')).toBeInTheDocument();
    expect(requests.at(-1)).toMatchObject({ method: 'DELETE', path: '/documents/d1' });
  });

  it('shows submitted documents without any way to change them', async () => {
    open(`/student/applications/${ID}`, (request) =>
      request.path === `/applications/${ID}`
        ? jsonResponse(
            application({
              status: 'SUBMITTED',
              can_edit: false,
              missing: [],
              documents: [
                slot({ file: { ...FILE, version_no: 2 }, earlier_files: [FILE], same_file_as: ['ST certificate'] }),
                slot({ slot_key: 'c', label: 'Photograph' }),
              ],
            }),
          )
        : undefined,
    );
    expect(await screen.findByText('Documents you submitted')).toBeInTheDocument();
    expect(screen.getByText('Earlier versions (1)')).toBeInTheDocument();
    expect(screen.getByText(/also uploaded for: ST certificate/)).toBeInTheDocument();
    expect(screen.getByText('No file was given.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'View Income certificate' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /replace|remove|upload/i })).not.toBeInTheDocument();
  });
});

describe('profile', () => {
  it('sends only the last four bank digits and shows errors beside the field', async () => {
    const user = userEvent.setup();
    let fail = true;
    const { requests } = open('/student/profile', (request) => {
      const response = { profile: PROFILE, missing_fields: [], completeness_percent: 100 };
      if (request.method !== 'PUT') return jsonResponse(response);
      if (fail) {
        return errorResponse(422, 'VALIDATION_ERROR', 'Please check.', [
          { field: 'tribe_name', issue: 'Do not enter an Aadhaar number.' },
        ]);
      }
      return jsonResponse({
        ...response,
        profile: { ...PROFILE, bank_account_masked: 'XXXXXX4321' },
      });
    });
    await user.type(await screen.findByLabelText(/^tribe/i), '123412341234');
    await user.type(screen.getByLabelText(/last 4 digits/i), '43219999');
    await user.click(screen.getByRole('button', { name: 'Save profile' }));
    expect(await screen.findByText('Do not enter an Aadhaar number.')).toBeInTheDocument();
    fail = false;
    await user.click(screen.getByRole('button', { name: 'Save profile' }));
    expect(await screen.findByText(/on file: XXXXXX4321/i)).toBeInTheDocument();
    const body = requests.filter((request) => request.method === 'PUT')[1].body as Record<string, unknown>;
    expect(body.bank_account_last4).toBe('4321');
    expect(body.father_annual_income).toBeNull();
  });
});

describe('dashboard and notifications', () => {
  it('points out drafts that nobody can review yet', async () => {
    open('/student', (request) =>
      request.path === '/students/me/dashboard'
        ? jsonResponse({
            student_code: 'S',
            full_name: 'Synthetic Student',
            profile_completeness: 40,
            active_applications_count: 1,
            corrections_pending_count: 0,
            unread_notifications: 2,
            applications: [application()],
          })
        : undefined,
    );
    expect(await screen.findByText(/nobody can review a draft/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Complete profile' })).toHaveAttribute('href', '/student/profile');
  });

  it('marks notifications as read', async () => {
    const user = userEvent.setup();
    let read = false;
    open('/student/notifications', (request) => {
      if (request.path === '/notifications/read-all') {
        read = true;
        return new Response(null, { status: 204 });
      }
      return jsonResponse({
        items: [
          {
            id: 'n1',
            type: 'application_submitted',
            title: 'Application submitted',
            body: 'Your application was submitted.',
            entity_type: 'application',
            entity_id: ID,
            read_at: read ? '2026-12-29T00:00:00Z' : null,
            created_at: '2026-12-29T00:00:00Z',
          },
        ],
        total: 1,
        page: 1,
        pages: 1,
        unread: read ? 0 : 1,
      });
    });
    await user.click(await screen.findByRole('button', { name: 'Mark all as read' }));
    await waitFor(() => expect(screen.queryByText('New')).not.toBeInTheDocument());
    expect(screen.getByRole('link', { name: 'Open application' })).toHaveAttribute(
      'href',
      `/student/applications/${ID}`,
    );
  });
});
