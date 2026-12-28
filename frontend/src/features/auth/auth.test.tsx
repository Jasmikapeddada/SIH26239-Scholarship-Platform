import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { resetAuthState } from '../../api/client';
import App from '../../app/App';
import {
  ADMIN_ME,
  authFor,
  FORCED_OFFICER_ME,
  OFFICER_ME,
  STUDENT_ME,
  unauthenticatedRefresh,
} from '../../test/authFixtures';
import { errorResponse, jsonResponse, mockFetch } from '../../test/mockApi';

beforeEach(() => {
  resetAuthState();
  window.history.pushState({}, '', '/');
});

afterEach(() => {
  vi.restoreAllMocks();
  resetAuthState();
});

async function signIn(
  user: ReturnType<typeof userEvent.setup>,
  email: string,
  password: string,
) {
  await user.type(await screen.findByLabelText(/^email/i), email);
  await user.type(screen.getByLabelText(/^password/i), password);
  await user.click(screen.getByRole('button', { name: /^sign in$/i }));
}

describe('authentication and role-aware routing', () => {
  it('redirects unauthenticated visitors to student sign-in and returns to the portal after login', async () => {
    window.history.pushState({}, '', '/student');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/login') {
        return jsonResponse(authFor(STUDENT_ME, 'login-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(STUDENT_ME);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /student sign in/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/login/student');

    await signIn(user, 'student@example.test', 'Synthetic-Phrase-9xQ!');

    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic student/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/student');
    expect(screen.getByText(/your student portal is ready/i)).toBeInTheDocument();

    const login = requests.find((request) => request.path === '/auth/login');
    expect(login?.body).toEqual({
      email: 'student@example.test',
      password: 'Synthetic-Phrase-9xQ!',
    });
    const meCalls = requests.filter((request) => request.path === '/auth/me');
    expect(meCalls.at(-1)?.headers.get('Authorization')).toBe('Bearer login-access-token');
  });

  it('shows the API error message when sign-in fails and stays on the form', async () => {
    window.history.pushState({}, '', '/login/student');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/login') {
        return errorResponse(401, 'UNAUTHENTICATED', 'Invalid email or password.');
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    await signIn(user, 'student@example.test', 'Wrong-Password-1!');

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.');
    expect(
      screen.getByRole('heading', { level: 1, name: /student sign in/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/login/student');
    expect(requests.filter((request) => request.path === '/auth/refresh')).toHaveLength(1);
  });

  it('registers a new student after client-side confirmation and lands in the student portal', async () => {
    window.history.pushState({}, '', '/register');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/register') {
        return jsonResponse(authFor(STUDENT_ME, 'register-access-token'), 201);
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(STUDENT_ME);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /create a student account/i }),
    ).toBeInTheDocument();

    await user.type(screen.getByLabelText(/^email/i), 'new.student@example.test');
    await user.type(screen.getByLabelText(/^full name/i), 'New Synthetic Student');
    await user.type(screen.getByLabelText(/^mobile \(optional\)/i), '9000000001');
    await user.type(screen.getByLabelText(/^password/i), 'Synthetic-Phrase-9xQ!');
    await user.type(screen.getByLabelText(/^confirm password/i), 'Synthetic-Phrase-9xQ?');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByText(/passwords do not match/i)).toBeInTheDocument();
    expect(requests.some((request) => request.path === '/auth/register')).toBe(false);

    const confirm = screen.getByLabelText(/^confirm password/i);
    await user.clear(confirm);
    await user.type(confirm, 'Synthetic-Phrase-9xQ!');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic student/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/student');

    const registration = requests.find((request) => request.path === '/auth/register');
    expect(registration?.body).toEqual({
      email: 'new.student@example.test',
      full_name: 'New Synthetic Student',
      password: 'Synthetic-Phrase-9xQ!',
      mobile: '9000000001',
    });
  });

  it('lands officer accounts in the officer portal', async () => {
    window.history.pushState({}, '', '/login/officer');
    mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/login') {
        return jsonResponse(authFor(OFFICER_ME, 'officer-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(OFFICER_ME);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    await signIn(user, 'district.officer@example.test', 'Synthetic-Demo-8rT!');

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /welcome, synthetic district officer/i,
      }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/officer');
    expect(screen.getByText(/your officer portal is ready/i)).toBeInTheDocument();
    expect(screen.getAllByText('District Officer').length).toBeGreaterThan(0);
  });

  it('lands administrator accounts in the admin portal even when signed in via the officer form', async () => {
    window.history.pushState({}, '', '/login/officer');
    mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/login') {
        return jsonResponse(authFor(ADMIN_ME, 'admin-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(ADMIN_ME);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    await signIn(user, 'admin@example.test', 'Synthetic-Secret-4mZ!');

    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic administrator/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/admin');
    expect(screen.getByText(/your admin portal is ready/i)).toBeInTheDocument();
    expect(screen.getAllByText('Administrator').length).toBeGreaterThan(0);
  });

  it('forwards already-authenticated visitors away from the sign-in page', async () => {
    window.history.pushState({}, '', '/login/student');
    mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(STUDENT_ME, 'boot-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(STUDENT_ME);
      }
      return undefined;
    });
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic student/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/student');
    expect(screen.queryByRole('heading', { name: /student sign in/i })).not.toBeInTheDocument();
  });

  it('sends a signed-in student who opens the admin portal to the forbidden page with a way back', async () => {
    window.history.pushState({}, '', '/admin');
    mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(STUDENT_ME, 'boot-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(STUDENT_ME);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /you do not have access to that page/i,
      }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/forbidden');
    const portalLink = screen.getByRole('link', { name: /go to your portal/i });
    expect(portalLink).toHaveAttribute('href', '/student');

    await user.click(portalLink);
    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic student/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/student');
  });

  it('forces a password change when must_change_password is set, then returns to the portal', async () => {
    window.history.pushState({}, '', '/officer');
    let meCalls = 0;
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(FORCED_OFFICER_ME, 'boot-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        meCalls += 1;
        return jsonResponse(meCalls === 1 ? FORCED_OFFICER_ME : OFFICER_ME);
      }
      if (request.method === 'POST' && request.path === '/auth/change-password') {
        return jsonResponse(authFor(OFFICER_ME, 'new-access-token'));
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /^change password$/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/change-password');
    expect(screen.getByText(/password change required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/^current password/i), 'Synthetic-Demo-8rT!');
    await user.type(screen.getByLabelText(/^new password/i), 'Synthetic-NewPass-7wK!');
    await user.type(screen.getByLabelText(/^confirm new password/i), 'Synthetic-NewPass-7wK!');
    await user.click(screen.getByRole('button', { name: /update password/i }));

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: /welcome, synthetic district officer/i,
      }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/officer');

    const change = requests.find((request) => request.path === '/auth/change-password');
    expect(change?.body).toEqual({
      current_password: 'Synthetic-Demo-8rT!',
      new_password: 'Synthetic-NewPass-7wK!',
    });
    expect(change?.headers.get('Authorization')).toBe('Bearer boot-access-token');
    const meCallsRecorded = requests.filter((request) => request.path === '/auth/me');
    expect(meCallsRecorded.at(-1)?.headers.get('Authorization')).toBe('Bearer new-access-token');
    expect(meCallsRecorded).toHaveLength(2);
  });

  it('signs out from the portal via the CSRF-protected logout endpoint', async () => {
    window.history.pushState({}, '', '/student');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(STUDENT_ME, 'boot-access-token'));
      }
      if (request.method === 'GET' && request.path === '/auth/me') {
        return jsonResponse(STUDENT_ME);
      }
      if (request.method === 'POST' && request.path === '/auth/logout') {
        return new Response(null, { status: 204 });
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /welcome, synthetic student/i }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /sign out/i }));

    expect(
      await screen.findByRole('heading', { level: 1, name: /choose your portal/i }),
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/login');

    const logout = requests.find((request) => request.path === '/auth/logout');
    expect(logout?.headers.get('X-Requested-With')).toBe('fetch');
    expect(logout?.credentials).toBe('include');
  });

  it('shows a generic forgot-password confirmation and a development-only link when a dev token is returned', async () => {
    window.history.pushState({}, '', '/forgot-password');
    const message =
      'If an account with that email exists, password reset instructions have been issued.';
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/forgot-password') {
        return jsonResponse({ message, dev_token: 'dev-reset-token-1234567890' }, 202);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /forgot password/i }),
    ).toBeInTheDocument();
    await user.type(screen.getByLabelText(/^email/i), 'student@example.test');
    await user.click(screen.getByRole('button', { name: /send reset instructions/i }));

    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(screen.getByText('dev-reset-token-1234567890')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /continue to reset password/i })).toHaveAttribute(
      'href',
      '/reset-password?token=dev-reset-token-1234567890',
    );
    const forgot = requests.find((request) => request.path === '/auth/forgot-password');
    expect(forgot?.body).toEqual({ email: 'student@example.test' });
  });

  it('does not show a development reset link when the API omits the dev token', async () => {
    window.history.pushState({}, '', '/forgot-password');
    const message =
      'If an account with that email exists, password reset instructions have been issued.';
    mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/forgot-password') {
        return jsonResponse({ message }, 202);
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    await user.type(
      await screen.findByLabelText(/^email/i),
      'nobody.synthetic@example.test',
    );
    await user.click(screen.getByRole('button', { name: /send reset instructions/i }));

    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /continue to reset password/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/development-only reset link/i)).not.toBeInTheDocument();
  });

  it('resets the password with the token from the link and returns to sign in', async () => {
    window.history.pushState({}, '', '/reset-password?token=reset-token-1234567890');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') return unauthenticatedRefresh();
      if (request.method === 'POST' && request.path === '/auth/reset-password') {
        return jsonResponse({
          message: 'Password has been reset. Please sign in with your new password.',
        });
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole('heading', { level: 1, name: /reset password/i }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/^reset token/i)).toHaveValue('reset-token-1234567890');

    await user.type(screen.getByLabelText(/^new password/i), 'Synthetic-NewPass-7wK!');
    await user.type(screen.getByLabelText(/^confirm new password/i), 'Synthetic-NewPass-7wK!');
    await user.click(screen.getByRole('button', { name: /^reset password$/i }));

    expect(
      await screen.findByText(/password has been reset\. please sign in/i),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /go to sign in/i })).toHaveAttribute('href', '/login');
    const reset = requests.find((request) => request.path === '/auth/reset-password');
    expect(reset?.body).toEqual({
      token: 'reset-token-1234567890',
      new_password: 'Synthetic-NewPass-7wK!',
    });
  });
});
