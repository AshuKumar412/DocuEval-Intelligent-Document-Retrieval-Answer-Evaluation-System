import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import App from './App';
import { authService } from './services/api';

vi.mock('./services/api', async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    authService: {
      register: vi.fn(),
      login: vi.fn(),
      me: vi.fn(),
      logout: vi.fn(),
    },
  };
});

describe('DocuEval App Authentication & User-Focused UI', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.history.pushState({}, '', '/');
  });

  it('redirects unauthenticated users to LoginPage and navigates to RegisterPage', async () => {
    authService.me.mockRejectedValueOnce(new Error('Your session has expired. Please sign in again.'));
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Sign in to DocuEval')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Create an account'));
    expect(screen.getByText('Create DocuEval Account')).toBeInTheDocument();
    expect(screen.getByLabelText('Confirm Password')).toBeInTheDocument();
  });

  it('validates password mismatch on RegisterPage', async () => {
    authService.me.mockRejectedValueOnce(new Error('Your session has expired. Please sign in again.'));
    window.history.pushState({}, '', '/register');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Create DocuEval Account')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText('Full Name'), { target: { value: 'Jane Doe' } });
    fireEvent.change(screen.getByLabelText('Email Address'), { target: { value: 'jane@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'StrongPass!1' } });
    fireEvent.change(screen.getByLabelText('Confirm Password'), { target: { value: 'Mismatch!2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create Account' }));

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Password and confirmation password do not match.'
    );
  });

  it('renders protected SaaS pages without developer jargon', async () => {
    authService.me.mockResolvedValueOnce({
      id: 'u1',
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      is_active: true,
    });
    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument();
    });

    expect(screen.getByText('Jane Doe')).toBeInTheDocument();
    expect(screen.getByLabelText('Log out')).toBeInTheDocument();

    fireEvent.click(screen.getByText('My Documents'));
    expect(screen.getByRole('heading', { name: 'My Documents' })).toBeInTheDocument();

    fireEvent.click(screen.getByText('AI Assistant'));
    expect(screen.getByText('Evidence-Grounded AI Assistant')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Retrieval Playground'));
    expect(screen.getByText('Run Search')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Evaluation Center'));
    expect(screen.getByText('No evaluation results available.')).toBeInTheDocument();

    fireEvent.click(screen.getByText('System Monitor'));
    expect(screen.getByText('Workspace Storage Usage')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Settings'));
    expect(screen.getByText('Account Information')).toBeInTheDocument();
    expect(screen.getByText('Document & Search Preferences')).toBeInTheDocument();
  });
});
