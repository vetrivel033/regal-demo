import { fireEvent, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { fixture } from '../test/fixture';
import { renderWith } from '../test/render';
import { Validation } from './Validation';

describe('Validation', () => {
  it('has one row per case in validation.cases', () => {
    renderWith(<Validation />, '#/validation');
    expect(screen.getAllByTestId('case-row')).toHaveLength(fixture.validation.cases.length);
  });

  it('filters by kind', () => {
    renderWith(<Validation />, '#/validation');
    fireEvent.change(screen.getByLabelText(/kind/i), { target: { value: 'invalid' } });
    expect(screen.getAllByTestId('case-row')).toHaveLength(1);
  });

  it('explains exit-class-only comparison and shows the discrepancy category', () => {
    renderWith(<Validation />, '#/validation');
    expect(screen.getByTestId('exit-class-only-note')).toHaveTextContent(/case_gamma is compared on exit class only/);
    expect(screen.getAllByText('legacy_defect').length).toBeGreaterThan(0);
  });

  it('shows environment details and per-output values from the data', () => {
    renderWith(<Validation />, '#/validation');
    expect(screen.getByText(/FIXTURE-VERSION-Q/)).toBeInTheDocument();
    expect(screen.getByText(/FIXTURE-SDK-Z/)).toBeInTheDocument();
    fireEvent.click(within(screen.getAllByTestId('case-row')[0]).getByRole('button'));
    const outputs = screen.getByTestId('outputs-case_alpha');
    expect(within(outputs).getAllByText('8.7654321')).toHaveLength(2);
    // angle-window caveat appears next to angle keys
    expect(screen.getByTestId('angle-caveat')).toHaveTextContent(/label caveat/i);
    expect(screen.getByTestId('angle-caveat').querySelector('a')!.getAttribute('href')).toContain('line=7');
  });

  it('says "no outputs printed" for a case with zero outputs', () => {
    renderWith(<Validation />, '#/validation');
    const row = screen.getAllByTestId('case-row').find((r) => r.textContent?.includes('case_delta'))!;
    expect(row).toHaveTextContent('no outputs printed');
    expect(row).not.toHaveTextContent('0/0');
  });
});
