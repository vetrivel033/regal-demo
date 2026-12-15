import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { fixture } from '../test/fixture';
import { renderWith } from '../test/render';
import { AngleCaveat, angleWindowFinding } from './AngleCaveat';

describe('AngleCaveat', () => {
  it('contains no digit that is not in its data source (the finding text or its line number)', () => {
    renderWith(<AngleCaveat />);
    const f = angleWindowFinding(fixture.notes)!;
    const allowed = new Set(`${f.text}${f.start}`.match(/\d/g) ?? []);
    const digits = (screen.getByTestId('angle-caveat').textContent ?? '').match(/\d/g) ?? [];
    for (const d of digits) expect(allowed.has(d)).toBe(true);
    expect(screen.getByTestId('angle-caveat')).toHaveTextContent('They are wrong for other ratios.');
  });
});
