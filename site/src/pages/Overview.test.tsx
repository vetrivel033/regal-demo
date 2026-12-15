import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { fixture } from '../test/fixture';
import { renderWith } from '../test/render';
import { Overview } from './Overview';

describe('Overview (values come from data, not the page)', () => {
  it('shows anchor report values and computed values from the fixture', () => {
    renderWith(<Overview />);
    const anchors = screen.getByTestId('anchors');
    expect(anchors).toHaveTextContent('9.9');
    expect(anchors).toHaveTextContent('3.1415926');
    expect(anchors).toHaveTextContent('6.6');
    expect(anchors).toHaveTextContent('2.7182818');
    expect(anchors).not.toHaveTextContent('1.2');
  });

  it('shows validation counts from the fixture', () => {
    renderWith(<Overview />);
    const counts = screen.getByTestId('validation-counts');
    expect(counts).toHaveTextContent(/3 cases/);
    expect(counts).toHaveTextContent(/2 passed/);
    expect(counts).toHaveTextContent(/1 failed/);
    expect(counts).not.toHaveTextContent(/29/);
  });

  it('lists every finding with a link into the explorer', () => {
    renderWith(<Overview />);
    const list = screen.getByTestId('findings');
    expect(list.querySelectorAll('li')).toHaveLength(fixture.notes.filter((n) => n.kind === 'finding').length);
    expect(list.querySelector('a')!.getAttribute('href')).toMatch(/#\/explorer\?/);
  });

  it('states scope plainly', () => {
    renderWith(<Overview />);
    const text = document.body.textContent ?? '';
    expect(text).toMatch(/Unclassified/);
    expect(text).toMatch(/not Regal Rexnord code/i);
    expect(text).toMatch(/not a claim of prior Fortran migration work/i);
    expect(text).toMatch(/precomputed/i);
  });
});

describe('Overview headline note and failed case', () => {
  it('does not say the values differ, and shows the full finding text', () => {
    renderWith(<Overview />);
    const text = document.body.textContent ?? '';
    expect(text).not.toMatch(/differ/i);
    const f = fixture.notes.find((n) => n.kind === 'finding' && n.start === 3)!;
    expect(text).toContain(f.text);
  });

  it('names the failed case with its category and note, linked', () => {
    renderWith(<Overview />);
    const line = screen.getByTestId('failed-case');
    expect(line).toHaveTextContent('case_gamma');
    expect(line).toHaveTextContent('legacy_defect');
    expect(line).toHaveTextContent('Fixture overrun note.');
    expect(line.querySelector('a')!.getAttribute('href')).toMatch(/case=case_gamma/);
  });
});

describe('no hard-coded numbers', () => {
  it('pages show the fixture environment, not the real run', async () => {
    const { Validation } = await import('./Validation');
    renderWith(<Validation />, '#/validation');
    const text = document.body.textContent ?? '';
    expect(text).toContain('2031-07-04');
    expect(text).not.toMatch(/13\.3\.0/);
    expect(text).not.toMatch(/8\.0\.134/);
  });
});
