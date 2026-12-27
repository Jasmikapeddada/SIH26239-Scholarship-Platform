import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { Badge, Callout, DataTable, Stepper } from '../components/ui';

afterEach(() => {
  vi.restoreAllMocks();
});

function mockHealthOk() {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify({ status: 'ok', version: '0.1.0', checks: { database: 'ok', storage: 'ok' } }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    ),
  );
}

describe('App', () => {
  it('renders the prototype notice and foundation landing page', async () => {
    mockHealthOk();
    render(<App />);
    expect(
      screen.getByRole('heading', { level: 1, name: /scholarship management, made clear/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/not a government of india portal/i, { selector: 'div' })).toBeInTheDocument();
    expect(screen.getByText(/development foundation only/i)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText(/platform status: ok/i)).toBeInTheDocument());
  });

  it('reports API unavailability without crashing', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('network down'));
    render(<App />);
    await waitFor(() => expect(screen.getByText(/platform status unavailable/i)).toBeInTheDocument());
  });
});

describe('base UI kit', () => {
  it('renders status badges with accessible text prefixes', () => {
    render(
      <Badge tone="warning" srLabel="Application status">
        Correction required
      </Badge>,
    );
    expect(screen.getByText(/application status/i)).toBeInTheDocument();
    expect(screen.getByText(/correction required/i)).toBeInTheDocument();
  });

  it('marks the current step in the stepper', () => {
    render(
      <Stepper
        current={1}
        steps={[
          { key: 'a', label: 'Profile' },
          { key: 'b', label: 'Form' },
          { key: 'c', label: 'Documents' },
        ]}
      />,
    );
    expect(screen.getByText('Form').closest('li')).toHaveAttribute('aria-current', 'step');
  });

  it('shows an empty state instead of an empty table', () => {
    render(
      <DataTable
        caption="Applications"
        columns={[{ key: 'no', header: 'Application no', render: () => null }]}
        rows={[]}
        rowKey={() => 'none'}
        emptyTitle="No applications"
      />,
    );
    expect(screen.getByText('No applications')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('renders notices with a semantic role', () => {
    render(<Callout tone="danger" title="Upload failed">File is too large.</Callout>);
    expect(screen.getByRole('alert')).toHaveTextContent('Upload failed');
  });
});
