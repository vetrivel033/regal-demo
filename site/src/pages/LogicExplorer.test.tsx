import { fireEvent, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { renderWith } from '../test/render';
import { LogicExplorer } from './LogicExplorer';

const row = (line: number) => screen.getByTestId(`line-${line}`);

describe('LogicExplorer', () => {
  it('marks lines with zero count in every complete case "never executed in our tests"', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN');
    // line 11 is 0 in both complete cases (the incomplete case is not evidence)
    expect(within(row(11)).getByText('never executed in our tests')).toBeInTheDocument();
    // line 7 is 0 in case_alpha but ran in case_beta
    expect(within(row(7)).queryByText('never executed in our tests')).toBeNull();
    // non-executable line has no marker
    expect(within(row(9)).queryByText('never executed in our tests')).toBeNull();
  });

  it('shows counts for the chosen case and flags lines not executed in it', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN&case=case_beta');
    expect(within(row(7)).getByText('3')).toBeInTheDocument();
    expect(row(5)).toHaveAttribute('data-coverage', 'not-run');
    expect(row(7)).toHaveAttribute('data-coverage', 'ran');
    expect(row(9)).toHaveAttribute('data-coverage', 'none');
  });

  it('does not use an incomplete case as evidence of what ran', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN&case=case_gamma');
    expect(screen.getByRole('status')).toHaveTextContent(/did not complete/i);
    expect(row(4)).toHaveAttribute('data-coverage', 'none');
  });

  it('lists jumps into a clicked label, including computed GOTO sources', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN');
    fireEvent.click(screen.getByRole('button', { name: 'Label 30' }));
    const panel = screen.getByTestId('jumps-into');
    expect(within(panel).getByText(/computed GO TO/)).toBeInTheDocument();
    expect(within(panel).getByText(/arithmetic IF/)).toBeInTheDocument();
    expect(within(panel).getByText(/DO loop end/)).toBeInTheDocument();
  });

  it('labels an unverified note "Unverified" and a verified one "Verified"', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN');
    const unverified = screen.getByTestId('note-MAIN-11-11');
    expect(within(unverified).getByText('Unverified')).toBeInTheDocument();
    const verified = screen.getByTestId('note-MAIN-3-6');
    expect(within(verified).getByText('Verified')).toBeInTheDocument();
    expect(within(verified).getByText('case_alpha:L4=1')).toBeInTheDocument();
  });

  it('shows the substitutions made for the chosen case', () => {
    renderWith(<LogicExplorer />, '#/explorer?routine=MAIN&case=case_beta');
    expect(screen.getAllByText('      N1=23'.trim()).length).toBeGreaterThan(0);
  });
});
