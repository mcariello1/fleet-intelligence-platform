import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('foundation page', () => {
  it('identifies the platform and synthetic scope', () => {
    render(<App />);
    expect(screen.getByRole('heading', { level: 1, name: 'Fleet Failure Intelligence' }))
      .toBeInTheDocument();
    expect(screen.getByText('Synthetic fleet analysis for engineering investigation.'))
      .toBeInTheDocument();
  });

  it('shows an honest empty foundation state', () => {
    render(<App />);
    expect(screen.getByRole('status')).toHaveTextContent('No fleet data loaded.');
  });
});
