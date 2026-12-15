import { useData } from '../lib/DataContext';
import { explorerHref } from '../lib/router';
import type { Note } from '../lib/types';

/** The finding about mislabelled angle windows (the window label divides by a constant, not the ratio). */
export function angleWindowFinding(notes: Note[]): Note | undefined {
  return notes.find((n) => n.kind === 'finding' && /window/i.test(n.text) && /label/i.test(n.text));
}

export function AngleCaveat({ compact }: { compact?: boolean }) {
  const { notes } = useData();
  const f = angleWindowFinding(notes);
  if (!f) return null;
  const link = <a href={explorerHref(f.start, f.routine)}>finding at line {f.start}</a>;
  if (compact) return <span className="small">(label caveat: see {link})</span>;
  return (
    <div className="caveat" data-testid="angle-caveat">
      <strong>Label caveat:</strong> the <code>gN.angle[…]</code> keys use the window labels the original program prints.
      Those labels are only gear angles when the tooth ratio is 2; for other ratios they are mislabelled. See the {link}.
    </div>
  );
}
