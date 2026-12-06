import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import App from './App';

describe('DocuEval App', () => {
  it('renders sidebar navigation and overview heading', () => {
    render(<App />);
    expect(screen.getByText('DocuEval')).toBeInTheDocument();
    expect(screen.getByText('System Overview')).toBeInTheDocument();
    expect(screen.getByText('Documents')).toBeInTheDocument();
    expect(screen.getByText('AI Assistant')).toBeInTheDocument();
    expect(screen.getByText('Retrieval Playground')).toBeInTheDocument();
    expect(screen.getByText('Evaluation Center')).toBeInTheDocument();
    expect(screen.getByText('Benchmark Lab')).toBeInTheDocument();
    expect(screen.getByText('Evaluation Dataset')).toBeInTheDocument();
    expect(screen.getByText('System Monitor')).toBeInTheDocument();
    expect(screen.getByText('Settings')).toBeInTheDocument();
  });

  it('navigates to Retrieval Playground and Benchmark Lab', () => {
    render(<App />);
    fireEvent.click(screen.getByText('Retrieval Playground'));
    expect(screen.getByText('Run Retrieval')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Benchmark Lab'));
    expect(screen.getByText('Run 4-Strategy Benchmark')).toBeInTheDocument();
  });
});
