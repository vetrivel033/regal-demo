import { Fragment, useEffect, useMemo, useRef, useState } from 'react';
import { CodeGutter, ROW, gutterWidth } from '../components/CodeGutter';
import { FlowDiagram } from '../components/FlowDiagram';
import { NoteCard } from '../components/NoteCard';
import { NEVER_EXECUTED, NOT_EXECUTED_IN_CASE, neverExecutedLines } from '../lib/coverage';
import { useData } from '../lib/DataContext';
import { EDGE_KIND_LABEL, blockRange, displayRange, jumpsInto, jumpsOut, labelLines, routineOfLine } from '../lib/flow';
import { href, useRoute } from '../lib/router';
import type { FlowEdge, FlowRoutine } from '../lib/types';

type Tab = 'notes' | 'label' | 'case' | 'flow';
const ALL = '';

const kindClass = (k: string) => (k === 'goto' ? 'kind-goto' : k === 'do_end' ? 'kind-do_end' : 'kind-other');
const isComment = (s: string) => /^[cC*!]/.test(s);

export function LogicExplorer() {
  const data = useData();
  const route = useRoute();
  const routines = data.flow.routines;
  const src = useMemo(() => data.fortranSource.split('\n'), [data.fortranSource]);
  const never = useMemo(() => neverExecutedLines(data.coverage), [data.coverage]);
  const completeCases = data.coverage.filter((c) => c.complete);

  const fromRoute = () => {
    const line = Number(route.params.get('line')) || undefined;
    const rname = route.params.get('routine') ?? (line ? routineOfLine(routines, line)?.name : undefined);
    return {
      routine: routines.find((r) => r.name === rname) ?? routines[0],
      caseId: route.params.get('case') ?? ALL,
      line,
    };
  };
  const init = fromRoute();
  const [routine, setRoutine] = useState<FlowRoutine>(init.routine);
  const [caseId, setCaseId] = useState<string>(init.caseId);
  const [selLine, setSelLine] = useState<number | undefined>(init.line);
  const [selLabel, setSelLabel] = useState<number | undefined>();
  const [noteRange, setNoteRange] = useState<[number, number] | undefined>();
  const [tab, setTab] = useState<Tab>('notes');
  const paneRef = useRef<HTMLDivElement>(null);
  const sideRef = useRef<HTMLDivElement>(null);
  const routeKey = route.params.toString();

  useEffect(() => {
    const s = fromRoute();
    setRoutine(s.routine); setCaseId(s.caseId); setSelLine(s.line);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routeKey]);

  // keep the URL shareable without triggering navigation
  useEffect(() => {
    const h = href('/explorer', { routine: routine.name, case: caseId || undefined, line: selLine });
    if (window.location.hash !== h) window.history.replaceState(null, '', h);
  }, [routine, caseId, selLine]);

  const [first, last] = displayRange(routines, routine);
  const lines = Array.from({ length: last - first + 1 }, (_, i) => first + i);

  useEffect(() => {
    const pane = paneRef.current;
    if (!pane) return;
    if (selLine === undefined || selLine < first || selLine > last) { pane.scrollTop = 0; return; }
    pane.scrollTop = Math.max(0, (selLine - first) * ROW - pane.clientHeight / 3);
  }, [selLine, routine.name, first, last]);

  // bring the first note covering the selected line into view
  useEffect(() => {
    const side = sideRef.current;
    if (!side || tab !== 'notes') return;
    const el = side.querySelector<HTMLElement>('.note.active');
    side.scrollTop = el ? Math.max(0, el.offsetTop - 8) : 0;
  }, [selLine, tab, routine.name]);

  const cov = data.coverage.find((c) => c.case_id === caseId);
  const covUsable = cov && cov.complete ? cov : undefined;
  const run = data.fortranRuns.find((r) => r.case_id === caseId);
  const caseFile = data.cases.find((c) => c.id === caseId);
  const subs = new Map((run?.substitutions ?? []).map((s) => [s.line, s]));
  const labelAt = new Map(labelLines(routine).map((l) => [l.line, l.label]));
  const routineNotes = data.notes.filter((n) => n.routine === routine.name).sort((a, b) => a.start - b.start || a.end - b.end);
  const coversSel = (s: number, e: number) => selLine !== undefined && selLine >= s && selLine <= e;
  const G = gutterWidth(routine);

  const selectRoutine = (name: string) => {
    const r = routines.find((x) => x.name === name);
    if (r) { setRoutine(r); setSelLine(undefined); setSelLabel(undefined); setNoteRange(undefined); }
  };
  const goLine = (line: number) => {
    const r = routineOfLine(routines, line);
    if (r && r.name !== routine.name) setRoutine(r);
    setSelLine(line);
  };
  const clickLabel = (label: number) => { setSelLabel(label); setTab('label'); setSelLine(routine.labels[String(label)]); };
  const clickLine = (line: number) => {
    setSelLine(line);
    const lab = labelAt.get(line);
    if (lab !== undefined) setSelLabel(lab);
  };

  const edgeItem = (e: FlowEdge, dir: 'in' | 'out') => {
    const line = dir === 'in' ? e.from_line : routine.labels[String(e.to_label)];
    return (
      <li key={`${dir}${e.from_line}-${e.to_label}-${e.kind}`}>
        <button className="linkbtn mono" onClick={() => goLine(line)}>line {line}</button>{' '}
        <span className={kindClass(e.kind)}>{EDGE_KIND_LABEL[e.kind] ?? e.kind}</span>
        {dir === 'out' && <> to label {e.to_label}</>}
        <div className="mono small muted">{(src[e.from_line - 1] ?? '').trim()}</div>
      </li>
    );
  };

  const caseOptions = ['normal', 'boundary', 'invalid'].map((kind) => ({
    kind,
    items: data.coverage.filter((c) => (data.cases.find((x) => x.id === c.case_id)?.kind ?? 'normal') === kind),
  }));

  return (
    <div className="page wide fill">
      <h1 style={{ fontSize: '1.3rem', marginBottom: 2 }}>Logic explorer</h1>
      <div className="ex-controls">
        <div className="routine-tabs" role="tablist" aria-label="Routine">
          {routines.map((r) => (
            <button key={r.name} className={r.name === routine.name ? 'active' : ''} onClick={() => selectRoutine(r.name)}>{r.name}</button>
          ))}
        </div>
        <label className="ctl">Test case
          <select value={caseId} onChange={(e) => { setCaseId(e.target.value); }} aria-label="Test case">
            <option value={ALL}>None: show how many of the {completeCases.length} completed cases ran each line</option>
            {caseOptions.map((g) => g.items.length > 0 && (
              <optgroup key={g.kind} label={g.kind}>
                {g.items.map((c) => <option key={c.case_id} value={c.case_id}>{c.case_id}{c.complete ? '' : ' (did not complete)'}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
        <div className="legend">
          <span><span className="sw" style={{ background: 'var(--ran-bg)', borderColor: 'var(--ran)' }} />ran (count)</span>
          <span><span className="sw" style={{ background: 'var(--notrun-bg)', borderColor: 'var(--notrun)' }} />{NOT_EXECUTED_IN_CASE}</span>
          <span className="tag never">{NEVER_EXECUTED}</span>
          <span><span className="kind-goto">→</span> GO TO</span>
          <span><span className="kind-do_end">⇢</span> DO loop end</span>
        </div>
      </div>
      {cov && !cov.complete && (
        <div className="banner-warn" role="status" style={{ marginBottom: 8 }}>
          Case <code>{cov.case_id}</code> did not complete (exit code {cov.exit_code}), so its line counts are not evidence of what ran.
          No lines are highlighted for it.
        </div>
      )}
      <div className="ex-main">
        <div className="code-pane" ref={paneRef} aria-label="Fortran source">
          <div className="code-rows">
            <CodeGutter routine={routine} firstLine={first} lineCount={lines.length} selectedLabel={selLabel} selectedLine={selLine} />
            {lines.map((ln) => {
              const text = src[ln - 1] ?? '';
              const c = covUsable?.lines[String(ln)];
              const ranCount = caseId === ALL ? completeCases.filter((x) => (x.lines[String(ln)] ?? 0) > 0).length : undefined;
              const executable = completeCases.some((x) => x.lines[String(ln)] !== undefined);
              let state: 'ran' | 'not-run' | 'none' = 'none';
              if (covUsable && c !== undefined) state = c > 0 ? 'ran' : 'not-run';
              const lab = labelAt.get(ln);
              const sub = caseId ? subs.get(ln) : undefined;
              const inNote = noteRange && ln >= noteRange[0] && ln <= noteRange[1];
              const comment = isComment(text);
              return (
                <div
                  key={ln}
                  data-testid={`line-${ln}`}
                  data-coverage={state}
                  className={`code-row ${inNote ? 'in-note' : ''} ${selLine === ln ? 'selected' : ''}`}
                  style={{ paddingLeft: G }}
                  onClick={() => clickLine(ln)}
                >
                  <span className="ln">{ln}</span>
                  <span className="cnt" title={caseId === ALL ? 'completed cases in which this line ran' : 'times this line ran in the chosen case'}>
                    {covUsable && c !== undefined ? c : ''}
                    {caseId === ALL && executable ? `${ranCount}/${completeCases.length}` : ''}
                  </span>
                  <span className={`txt ${comment ? 'cmt' : ''}`}>
                    {lab !== undefined && !comment ? (
                      <>
                        <button
                          className={`labelbtn ${selLabel === lab ? 'sel' : ''}`}
                          aria-label={`Label ${lab}`}
                          onClick={(e) => { e.stopPropagation(); clickLabel(lab); }}
                        >{text.slice(0, 5)}</button>
                        {text.slice(5)}
                      </>
                    ) : text}
                  </span>
                  {never.has(ln) && <span className="tag never">{NEVER_EXECUTED}</span>}
                  {state === 'not-run' && !never.has(ln) && <span className="tag notrun">{NOT_EXECUTED_IN_CASE}</span>}
                  {sub && <span className="tag subst" title={`Listing: ${sub.original.trim()}`}>this case: <code>{sub.replaced.trim()}</code></span>}
                </div>
              );
            })}
          </div>
        </div>

        <aside className="side">
          <div className="side-tabs" role="tablist">
            {([['notes', 'Notes'], ['label', 'Jumps'], ['case', 'Case'], ['flow', 'Flow diagram']] as [Tab, string][]).map(([t, name]) => (
              <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{name}</button>
            ))}
          </div>
          <div className="side-body" ref={sideRef}>
            {tab === 'notes' && (
              <div>
                <p className="small muted" style={{ marginBottom: 8 }}>
                  Plain-English notes for {routine.name}. {selLine !== undefined ? `Notes covering line ${selLine} are outlined. ` : 'Click a source line to outline the notes that cover it. '}
                  Verified notes were checked against the code and execution evidence; unverified notes are drafts.
                </p>
                {routineNotes.map((n, i) => (
                  <NoteCard key={i} note={n} active={coversSel(n.start, n.end)}
                    onSelectRange={(s, e) => { setNoteRange([s, e]); setSelLine(s); }}
                    onSelectCase={(c) => { if (data.coverage.some((x) => x.case_id === c)) setCaseId(c); }} />
                ))}
              </div>
            )}
            {tab === 'label' && (
              <div>
                {selLabel === undefined || routine.labels[String(selLabel)] === undefined ? (
                  <>
                    <p className="small muted">Click a label number in the source (red, underlined) or pick one here.</p>
                    <ul className="jumplist">
                      {labelLines(routine).map((l) => (
                        <li key={l.label}>
                          <button className="linkbtn mono" onClick={() => clickLabel(l.label)}>label {l.label}</button>{' '}
                          <span className="muted small">line {l.line}; {jumpsInto(routine, l.label).length} jump(s) in</span>
                        </li>
                      ))}
                    </ul>
                  </>
                ) : (() => {
                  const range = blockRange(routine, selLabel)!;
                  const into = jumpsInto(routine, selLabel);
                  const out = jumpsOut(routine, selLabel);
                  return (
                    <>
                      <h3 style={{ marginTop: 0 }}>Label {selLabel} <span className="muted small">(line {routine.labels[String(selLabel)]})</span></h3>
                      <div className="mono small" style={{ marginBottom: 8 }}>{src[routine.labels[String(selLabel)] - 1]}</div>
                      <h3>Jumps into here</h3>
                      <ul className="jumplist" data-testid="jumps-into">
                        {into.length ? into.map((e) => edgeItem(e, 'in')) : <li className="muted">None: reached only by falling through from the line above.</li>}
                      </ul>
                      <h3>Jumps out of this block <span className="muted small">(lines {range[0]}–{range[1]})</span></h3>
                      <ul className="jumplist" data-testid="jumps-out">
                        {out.length ? out.map((e) => edgeItem(e, 'out')) : <li className="muted">No jumps: control falls through to line {range[1] + 1}.</li>}
                      </ul>
                      <button className="linkbtn small" onClick={() => setSelLabel(undefined)}>All labels in {routine.name}</button>
                    </>
                  );
                })()}
              </div>
            )}
            {tab === 'case' && (
              <div>
                {!caseId ? <p className="muted">Choose a test case above to see its inputs and the listing lines changed for it.</p> : (
                  <>
                    <h3 style={{ marginTop: 0 }}><code>{caseId}</code> <span className="badge kind">{caseFile?.kind}</span></h3>
                    {caseFile?.source_note && <p className="small">{caseFile.source_note}</p>}
                    <p className="small muted">
                      Fortran exit code {run?.exit_code ?? '—'}; coverage {cov?.complete ? 'complete' : 'incomplete (not used as evidence)'}.
                    </p>
                    <h3>Listing lines changed for this case</h3>
                    {run && run.substitutions.length > 0 ? (
                      <table className="data compact">
                        <thead><tr><th>Line</th><th>Listing</th><th>This case</th></tr></thead>
                        <tbody>
                          {run.substitutions.map((s) => (
                            <tr key={s.line}>
                              <td><button className="linkbtn mono" onClick={() => goLine(s.line)}>{s.line}</button></td>
                              <td className="mono">{s.original.trim()}</td>
                              <td className="mono">{s.replaced.trim()}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : <p className="small">None: this case runs the listing's own values.</p>}
                    <h3>Inputs</h3>
                    <dl className="kv">
                      {Object.entries(caseFile?.inputs ?? {}).map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{String(v)}</dd></Fragment>)}
                    </dl>
                    <p className="small"><a href={href('/validation', { case: caseId })}>Compare Fortran and C# outputs for this case</a></p>
                  </>
                )}
              </div>
            )}
            {tab === 'flow' && (
              <FlowDiagram routine={routine} routines={routines} sourceLines={src} coverage={covUsable}
                selectedLine={selLine} onSelectLine={goLine} onSelectRoutine={selectRoutine} />
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
