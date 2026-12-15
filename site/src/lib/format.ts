import type { OutputValue } from './types';

/** Shows a value exactly as stored in the JSON (no rounding). */
export function fmt(v: OutputValue | undefined): string {
  if (v === null || v === undefined) return '—';
  return String(v);
}

/** Matches the angle-window keys g<n>.angle[...] whose labels are wrong when RMPG != 2. */
export const isAngleWindowKey = (name: string) => /^g\d+\.angle\[/.test(name);

/** Pulls the report's quoted value ("... 1.2 arc s") out of a case source_note. */
export function reportValueFromNote(note: string | undefined): string | undefined {
  if (!note) return undefined;
  const m = note.match(/(-?\d+(?:\.\d+)?)\s*arc\s*s\b/);
  return m ? m[1] : undefined;
}

export function firstSentence(text: string): string {
  const m = text.match(/^(.+?[.!?])(\s|$)/);
  return m ? m[1] : text;
}
