import type { Note } from '../lib/types';

interface Props {
  note: Note;
  active?: boolean;
  onSelectRange?: (start: number, end: number) => void;
  onSelectCase?: (caseId: string) => void;
}

const rangeText = (n: Note) => (n.start === n.end ? `L${n.start}` : `L${n.start}–${n.end}`);

/** Case id referenced by a coverage or case evidence ref, if any. */
function caseOfRef(type: string, ref: string): string | undefined {
  if (type === 'coverage') return ref.split(':')[0];
  if (type === 'case') {
    const parts = ref.split(':');
    return parts[0] === 'csharp' ? parts[1] : parts[0];
  }
  return undefined;
}

export function NoteCard({ note, active, onSelectRange, onSelectCase }: Props) {
  return (
    <div
      className={`note ${note.kind} ${note.verified ? 'verified' : 'unverified'} ${active ? 'active' : ''}`}
      data-testid={`note-${note.routine}-${note.start}-${note.end}`}
    >
      <div className="hd">
        {onSelectRange
          ? <button className="linkbtn rng" onClick={() => onSelectRange(note.start, note.end)}>{rangeText(note)}</button>
          : <span className="mono small">{rangeText(note)}</span>}
        <span className={`badge ${note.kind}`}>{note.kind === 'finding' ? 'Finding' : 'Explanation'}</span>
        {note.verified
          ? <span className="badge verified" title="Checked against the code and the execution evidence listed below">Verified</span>
          : <span className="badge unverified" title="AI-drafted, not yet checked: do not read as fact">Unverified</span>}
      </div>
      <div>{note.text}</div>
      {!note.verified && <div className="unv-text">AI-drafted and not yet checked against code and execution evidence. Not a statement of fact.</div>}
      <ul className="ev">
        <li>Evidence:</li>
        {note.evidence.map((e, i) => {
          const c = caseOfRef(e.type, e.ref);
          return (
            <li key={i}>
              {e.type}{' '}
              {c && onSelectCase
                ? <button className="linkbtn" title={`Show case ${c}`} onClick={() => onSelectCase(c)}><code>{e.ref}</code></button>
                : <code>{e.ref}</code>}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
