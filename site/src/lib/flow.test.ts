import { describe, expect, it } from 'vitest';
import { fixture } from '../test/fixture';
import { jumpsInto, jumpsOut, layoutArrows, routineBlocks } from './flow';

const main = fixture.flow.routines[0];

describe('jumpsInto', () => {
  it('returns every edge source into a label, including computed GOTO and arithmetic IF', () => {
    const into30 = jumpsInto(main, 30);
    expect(into30.map((e) => [e.from_line, e.kind])).toEqual([
      [4, 'computed_goto'], [6, 'arith_if'], [8, 'do_end'],
    ]);
    expect(jumpsInto(main, '10').map((e) => e.from_line)).toEqual([4]);
    expect(jumpsInto(main, 20).map((e) => e.kind)).toEqual(['computed_goto', 'arith_if']);
  });
  it('returns nothing for a label nobody jumps to', () => {
    expect(jumpsInto(main, 99)).toEqual([]);
  });
});

describe('jumpsOut', () => {
  it('lists edges leaving the block that starts at the label', () => {
    // block of label 10 is lines 5-6, line 6 is an arithmetic IF with two targets
    expect(jumpsOut(main, 10).map((e) => e.to_label)).toEqual([20, 30]);
  });
});

describe('layout', () => {
  it('never puts overlapping arrows in the same lane', () => {
    const { arrows } = layoutArrows(main);
    for (const a of arrows) for (const b of arrows) {
      if (a === b || a.lane !== b.lane) continue;
      const [a0, a1] = [Math.min(a.from, a.to), Math.max(a.from, a.to)];
      const [b0, b1] = [Math.min(b.from, b.to), Math.max(b.from, b.to)];
      expect(a1 < b0 || b1 < a0).toBe(true);
    }
  });
  it('splits a routine into blocks at its labels', () => {
    expect(routineBlocks(main).map((b) => [b.start, b.end])).toEqual([[2, 4], [5, 6], [7, 8], [9, 13]]);
  });
});
