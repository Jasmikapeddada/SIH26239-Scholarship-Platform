import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AppShell } from './AppShell';

const NAV = [
  { key: 'dashboard', label: 'Dashboard', to: '/student' },
  { key: 'schemes', label: 'Schemes', to: '/student/schemes' },
];

function renderShell() {
  return render(
    <MemoryRouter>
      <AppShell portalName="Student Portal" navItems={NAV} activeKey="dashboard">
        <p>Page</p>
      </AppShell>
    </MemoryRouter>,
  );
}

describe('AppShell small-screen menu', () => {
  it('opens every portal link and closes after navigation', async () => {
    const user = userEvent.setup();
    renderShell();
    const button = screen.getByRole('button', { name: 'Menu' });
    expect(button).toHaveAttribute('aria-expanded', 'false');

    await user.click(button);
    const menu = screen.getByRole('navigation', { name: 'Student Portal menu' });
    expect(button).toHaveAttribute('aria-expanded', 'true');
    expect(button).toHaveAttribute('aria-controls', menu.id);
    expect(within(menu).getByRole('link', { name: 'Dashboard' })).toHaveAttribute('aria-current', 'page');

    await user.click(within(menu).getByRole('link', { name: 'Schemes' }));
    expect(screen.queryByRole('navigation', { name: 'Student Portal menu' })).not.toBeInTheDocument();
  });

  it('closes with Escape and returns focus to the button', async () => {
    const user = userEvent.setup();
    renderShell();
    const button = screen.getByRole('button', { name: 'Menu' });
    await user.click(button);
    await user.tab();
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('navigation', { name: 'Student Portal menu' })).not.toBeInTheDocument();
    expect(button).toHaveFocus();
  });
});
