import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { renderWith } from '../test/render';
import { AssessmentMap } from './AssessmentMap';

describe('AssessmentMap', () => {
  it('names all seven assessment deliverables and no prices', () => {
    renderWith(<AssessmentMap />, '#/assessment');
    for (const d of [/inventory and build baseline/i, /dependency and shared-module register/i, /logic recovery/i,
      /target design options/i, /test baseline and tolerance approach/i, /migration plan/i, /risk register/i]) {
      expect(screen.getAllByText(d).length).toBeGreaterThan(0);
    }
    expect(document.body.textContent).not.toMatch(/[$€£]/);
  });
});
