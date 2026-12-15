import type { Coverage } from './types';

export const NEVER_EXECUTED = 'never executed in our tests';
export const NOT_EXECUTED_IN_CASE = 'not executed in this case';

/** Executable lines whose count is 0 in every complete case. Incomplete cases are not evidence. */
export function neverExecutedLines(coverage: Coverage[]): Set<number> {
  const complete = coverage.filter((c) => c.complete);
  const result = new Set<number>();
  if (complete.length === 0) return result;
  const lines = new Set<string>();
  complete.forEach((c) => Object.keys(c.lines).forEach((l) => lines.add(l)));
  for (const l of lines) {
    if (complete.every((c) => (c.lines[l] ?? 0) === 0)) result.add(Number(l));
  }
  return result;
}

/** Number of complete cases in which a line ran at least once. */
export function casesExecuting(coverage: Coverage[], line: number): number {
  return coverage.filter((c) => c.complete && (c.lines[String(line)] ?? 0) > 0).length;
}
