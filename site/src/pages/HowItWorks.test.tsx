import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { AiRunData } from '../lib/aiRun';
import { fixture } from '../test/fixture';
import { renderWith } from '../test/render';
import { HowItWorks } from './HowItWorks';

const run = {
  whole: { summary: { cases: 77, report_text_identical: 71 }, cases: [] },
  routines: [{ routine: 'FUNC', trials: 1111, mismatching_trials: 0, rule: '' }, { routine: 'NONLIN', trials: 2222, mismatching_trials: 3, rule: '' }],
  mutations: { planted: 2, caught: 1 },
} as unknown as AiRunData;

describe('How it works (landing page)', () => {
  it('shows five stages as chevrons, each saying who does the work', () => {
    renderWith(<HowItWorks run={run} />);
    const chev = screen.getByTestId('chevrons');
    expect(chev.querySelectorAll('li')).toHaveLength(5);
    expect(chev).toHaveTextContent('AI does it');
    expect(chev).toHaveTextContent('The original program decides');
    expect(chev).toHaveTextContent('Engineers decide');
  });

  it('reads stage results from data', () => {
    renderWith(<HowItWorks run={run} />);
    const v = fixture.validation.environment.counts;
    expect(screen.getByTestId('result-2')).toHaveTextContent(`${v.cases} test cases`);
    const r4 = screen.getByTestId('result-4');
    expect(r4).toHaveTextContent(`${v.passed} of ${v.cases} cases match`);
    expect(r4).toHaveTextContent('3 mismatches in 3,333 routine calls');
    expect(r4).toHaveTextContent('1 of 2 planted bugs caught');
    expect(r4).toHaveTextContent('71 of 77 reports identical');
    expect(screen.getByTestId('result-1')).toHaveTextContent(`${fixture.notes.length} notes`);
  });

  it('links each stage to the page that shows it', () => {
    renderWith(<HowItWorks run={run} />);
    const links = [...screen.getByTestId('stages').querySelectorAll('a')].map((a) => a.getAttribute('href'));
    for (const p of ['#/explorer', '#/validation', '#/side-by-side', '#/ai-run', '#/overview', '#/assessment']) expect(links).toContain(p);
  });
});
