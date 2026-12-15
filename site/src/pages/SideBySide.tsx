import { useEffect, useMemo, useRef, useState } from 'react';
import { ROW } from '../components/CodeGutter';
import { useData } from '../lib/DataContext';
import { routineOfLine } from '../lib/flow';
import { explorerHref, useRoute } from '../lib/router';
import type { MappingEntry } from '../lib/types';

const contains = (s: number, e: number, l: number) => l >= s && l <= e;
const shortFile = (f: string) => f.split('/').slice(-2).join('/');

function scrollTo(pane: HTMLDivElement | null, line: number) {
  if (!pane) return;
  pane.scrollTop = Math.max(0, (line - 1) * ROW - pane.clientHeight / 3);
}

export function SideBySide() {
  const data = useData();
  const route = useRoute();
  const fLines = useMemo(() => data.fortranSource.split('\n'), [data.fortranSource]);
  const mapping = data.mapping;
  const csFiles = useMemo(() => [...new Set(mapping.map((m) => m.csharp.file))], [mapping]);

  const initial = (() => {
    const l = Number(route.params.get('line'));
    const i = l ? mapping.findIndex((m) => contains(m.fortran.start, m.fortran.end, l)) : -1;
    return i >= 0 ? i : 0;
  })();
  const [sel, setSel] = useState<number>(initial);
  const [csFile, setCsFile] = useState<string>(mapping[initial]?.csharp.file ?? csFiles[0]);
  const [scrollKey, setScrollKey] = useState(0);
  const fPane = useRef<HTMLDivElement>(null);
  const cPane = useRef<HTMLDivElement>(null);
  const m: MappingEntry | undefined = mapping[sel];
  const routeLine = route.params.get('line');
  useEffect(() => {
    const l = Number(routeLine);
    const i = l ? mapping.findIndex((x) => contains(x.fortran.start, x.fortran.end, l)) : -1;
    if (i >= 0 && i !== sel) { setSel(i); setCsFile(mapping[i].csharp.file); setScrollKey((k) => k + 1); }
  }, [routeLine]); // eslint-disable-line react-hooks/exhaustive-deps
  const csText = data.csharpSources[csFile] ?? '';
  const cLines = useMemo(() => csText.replace(/\n$/, '').split('\n'), [csText]);

  useEffect(() => {
    if (!m) return;
    scrollTo(fPane.current, m.fortran.start);
    scrollTo(cPane.current, m.csharp.start);
  }, [scrollKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const select = (i: number, scroll: 'both' | 'f' | 'c' = 'both') => {
    setSel(i);
    setCsFile(mapping[i].csharp.file);
    if (scroll === 'both') setScrollKey((k) => k + 1);
    else requestAnimationFrame(() => {
      if (scroll === 'c') scrollTo(cPane.current, mapping[i].csharp.start);
      else scrollTo(fPane.current, mapping[i].fortran.start);
    });
  };

  const fCandidates = (l: number) => mapping.map((x, i) => ({ x, i })).filter(({ x }) => contains(x.fortran.start, x.fortran.end, l)).map(({ i }) => i);
  const cCandidates = (l: number) => mapping.map((x, i) => ({ x, i }))
    .filter(({ x }) => x.csharp.file === csFile && contains(x.csharp.start, x.csharp.end, l)).map(({ i }) => i);

  const pick = (cands: number[]) => {
    if (!cands.length) return undefined;
    const pos = cands.indexOf(sel);
    return pos >= 0 ? cands[(pos + 1) % cands.length] : cands[0];
  };

  const siblings = m ? mapping.map((x, i) => ({ x, i })).filter(({ x }) => x.fortran.start === m.fortran.start && x.fortran.end === m.fortran.end) : [];
  const fortranRoutine = m ? routineOfLine(data.flow.routines, m.fortran.start) : undefined;

  return (
    <div className="page wide fill">
      <h1 style={{ fontSize: '1.3rem', marginBottom: 6 }}>Side by side: Fortran and C#</h1>
      <div className="sbs-bar" aria-live="polite">
        {m ? (
          <>
            <div>
              <strong>Fortran</strong> <span className="mono">L{m.fortran.start}{m.fortran.end !== m.fortran.start ? `–${m.fortran.end}` : ''}</span>
              {fortranRoutine && <> in <a href={explorerHref(m.fortran.start, fortranRoutine.name)}>{fortranRoutine.name}</a></>}
              {'  →  '}
              <strong>C#</strong> <span className="mono">{m.csharp.member}</span>{' '}
              <span className="muted mono small">({shortFile(m.csharp.file)} L{m.csharp.start}–{m.csharp.end})</span>
              {siblings.length > 1 && (
                <span className="small"> · this Fortran range maps to {siblings.length} C# places:{' '}
                  {siblings.map(({ x, i }) => (
                    <button key={i} className="linkbtn mono" style={{ marginRight: 8, fontWeight: i === sel ? 700 : 400 }} onClick={() => select(i)}>{x.csharp.member}</button>
                  ))}
                </span>
              )}
            </div>
            <div className="small" style={{ marginTop: 4 }}>{m.note ?? <span className="muted">No mapping note for this range.</span>}</div>
          </>
        ) : <span className="muted">Click a Fortran or C# line.</span>}
      </div>
      <div className="sbs-main">
        <div className="sbs-col">
          <h3>
            <span title={data.fortranFile}>Fortran <span className="mono small muted">{data.fortranFile.split('/').pop()}</span></span>
            <label className="ctl small">Mapped range
              <select value={sel} onChange={(e) => select(Number(e.target.value))} style={{ maxWidth: 300 }}>
                {mapping.map((x, i) => (
                  <option key={i} value={i}>L{x.fortran.start}{x.fortran.end !== x.fortran.start ? `–${x.fortran.end}` : ''} → {x.csharp.member}</option>
                ))}
              </select>
            </label>
          </h3>
          <div className="code-pane" ref={fPane} aria-label="Fortran source">
            <div className="code-rows">
              {fLines.map((t, idx) => {
                const ln = idx + 1;
                const cands = fCandidates(ln);
                const active = !!m && contains(m.fortran.start, m.fortran.end, ln);
                return (
                  <div key={ln} data-testid={`f-line-${ln}`} data-active={active ? 'true' : 'false'}
                    className={`code-row ${cands.length ? 'mapped' : 'unmapped'}`}
                    onClick={() => { const i = pick(cands); if (i !== undefined) select(i, 'c'); }}>
                    <span className="ln">{ln}</span>
                    <span className={`txt ${/^[cC*!]/.test(t) ? 'cmt' : ''}`}>{t}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
        <div className="sbs-col">
          <h3>
            <span>C# (.NET)</span>
            <label className="ctl small">File
              <select value={csFile} onChange={(e) => setCsFile(e.target.value)} style={{ maxWidth: 360 }}>
                {Object.keys(data.csharpSources).sort().map((f) => <option key={f} value={f}>{shortFile(f)}</option>)}
              </select>
            </label>
          </h3>
          <div className="code-pane" ref={cPane} aria-label="C# source">
            <div className="code-rows">
              {cLines.map((t, idx) => {
                const ln = idx + 1;
                const cands = cCandidates(ln);
                const active = !!m && m.csharp.file === csFile && contains(m.csharp.start, m.csharp.end, ln);
                return (
                  <div key={ln} data-testid={`cs-line-${ln}`} data-active={active ? 'true' : 'false'}
                    className={`code-row ${cands.length ? 'mapped' : 'unmapped'}`}
                    onClick={() => { const i = pick(cands); if (i !== undefined) select(i, 'f'); }}>
                    <span className="ln">{ln}</span>
                    <span className="txt">{t}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
      <p className="small muted" style={{ marginTop: 6 }}>
        Line numbers in blue are inside a mapped range; click one to jump to its counterpart. Clicking again cycles through further mappings of the same line.
      </p>
    </div>
  );
}
