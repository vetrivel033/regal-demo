import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { AiRunData } from '../lib/aiRun';
import { AiRun } from './AiRun';

// Distinctive values, so the test can tell data from hard-coded text.
const run: AiRunData = {
  whole: {
    summary: { cases: 77, report_text_identical: 71, values_compared: 1, values_failed: 1,
      main_program_coverage: { executable_lines: 33, lines_never_run: [], branch_points: 2, lines_with_an_untaken_branch: [444] } },
    cases: [
      { case_id: 'ok_case', source: 'existing', fortran_exit: 0, csharp_exit: 0, csharp_stderr: '', report_text_identical: true, values_compared: 3, values_failed: 0, pass: true },
      { case_id: 'boom_case', source: 'ai-generated', fortran_exit: -11, csharp_exit: 2, csharp_stderr: 'array too small', report_text_identical: false, values_compared: 3, values_failed: 3, pass: false },
    ],
  },
  routines: [
    { routine: 'FUNC', trials: 1111, mismatching_trials: 0, rule: 'bit-exact' },
    { routine: 'NONLIN', trials: 2222, mismatching_trials: 3, rule: 'bit-exact' },
  ],
  trace: { cases: 55, skipped_array_overrun: 1, solves: 6543, mismatches: 0 },
  parallel: { fortran_one_caller: { calls: 900, wrong: 0 }, fortran_two_callers: { calls: 900, wrong: 432 }, csharp_two_callers: { calls: 900, wrong: 0 } },
  mutations: { planted: 2, caught: 1, clean_printed_report_check: { cases: 77, report_text_identical: 71 },
    mutations: [
      { id: 'a', description: 'Planted bug alpha', caught: true, failing_checks: ['X'], printed_report_check: { cases: 77, report_text_identical: 71 } },
      { id: 'b', description: 'Planted bug beta', caught: false, failing_checks: [], printed_report_check: { cases: 77, report_text_identical: 12 } },
    ] },
  routineCoverage: { executable_lines: 99, lines_run: 98, branch_outcomes: 40, branch_outcomes_taken: 39, untaken: [{ line: 321, source: 'IF (Q) R=1' }], compiler: 'GNU Fortran test' },
  timing: { stages: [{ label: 'start', at: '2026-01-01T00:00:00Z' }, { label: 'evidence-written', at: '2026-01-01T00:42:00Z' }] },
};

describe('AI run page (values come from data, not the page)', () => {
  it('computes the headline from the result files', () => {
    render(<AiRun run={run} />);
    const h = screen.getByTestId('ai-headline');
    expect(h).toHaveTextContent('3'); // 0 + 3 mismatches
    expect(h).toHaveTextContent('3,333 random calls');
    expect(h).toHaveTextContent('6,543 contact solves');
    expect(h).toHaveTextContent('71 of 77');
    expect(h).toHaveTextContent('1 of 2');
    expect(h).toHaveTextContent('42 min');
    expect(h).not.toHaveTextContent('45,000');
  });

  it('shows each planted bug, whether it was caught and the printed-report count', () => {
    render(<AiRun run={run} />);
    const m = screen.getByTestId('ai-mutations');
    expect(m).toHaveTextContent('Planted bug alpha');
    expect(m).toHaveTextContent('Missed');
    expect(m).toHaveTextContent('12 of 77');
  });

  it('shows the two-callers counts and the failing case with its category', () => {
    render(<AiRun run={run} />);
    expect(screen.getByTestId('ai-parallel')).toHaveTextContent('432');
    const d = screen.getByTestId('ai-differences');
    expect(d).toHaveTextContent('boom_case');
    expect(d).toHaveTextContent('array too small');
    expect(d).toHaveTextContent(/legacy defect/i);
    expect(d).not.toHaveTextContent('ok_case');
  });

  it('states its limits plainly', () => {
    render(<AiRun run={run} />);
    const t = screen.getByTestId('ai-limits').textContent ?? '';
    expect(t).toMatch(/Not a cold start/);
    expect(t).toMatch(/not measured/);
    expect(t).toMatch(/has not been done/);
  });
});
