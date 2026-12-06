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

describe('DocuEval App Authentication & Navigation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.history.pushState({}, '', '/');
  });

  it('redirects unauthenticated users to LoginPage and navigates to RegisterPage', async () => {
    authService.me.mockRejectedValueOnce(new Error('Authentication required.'));
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Sign in to DocuEval')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Create an account'));
    expect(screen.getByText('Create DocuEval Account')).toBeInTheDocument();
    expect(screen.getByLabelText('Confirm Password')).toBeInTheDocument();
  });

  it('validates password mismatch on RegisterPage', async () => {
    authService.me.mockRejectedValueOnce(new Error('Authentication required.'));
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

  it('renders protected dashboard and navigates when authenticated', async () => {
    authService.me.mockResolvedValueOnce({
      id: 'u1',
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      is_active: true,
    });
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('System Overview')).toBeInTheDocument();
    });

    expect(screen.getByText('Jane Doe')).toBeInTheDocument();
    expect(screen.getByLabelText('Log out')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Documents'));
    expect(screen.getByText('Document Management')).toBeInTheDocument();

    fireEvent.click(screen.getByText('AI Assistant'));
    expect(screen.getByText('Evidence-Grounded AI Assistant')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Evaluation Center'));
    expect(screen.getByText('No evaluation results available.')).toBeInTheDocument();
  });
});
