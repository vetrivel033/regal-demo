import { Fragment, useEffect, useState } from 'react';
import { AngleCaveat } from '../components/AngleCaveat';
import { useData } from '../lib/DataContext';
import { fmt, isAngleWindowKey } from '../lib/format';
import { explorerHref, useRoute } from '../lib/router';
import type { Tolerance, ValidationCase, ValidationOutput } from '../lib/types';

function maxAbsDiff(c: ValidationCase): number | undefined {
  const vals = (c.outputs ?? []).map((o) => o.abs_diff).filter((v): v is number => typeof v === 'number');
  return vals.length ? Math.max(...vals) : undefined;
}

function tolText(o: ValidationOutput): string {
  const t = o.tolerance;
  if (t.exact) return 'exact';
  const parts: string[] = [];
  if (t.abs !== undefined) parts.push(`abs ${t.abs}`);
  if (t.rel !== undefined) parts.push(`rel ${t.rel}`);
  return parts.join(', ');
}

/** Same matching as pipeline/compare.py: glob pattern on the key, first match wins. */
function toleranceFor(name: string, tols: Record<string, Tolerance>): [string, Tolerance] | undefined {
  for (const [pat, t] of Object.entries(tols)) {
    const re = new RegExp(`^${pat.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*')}$`);
    if (re.test(name)) return [pat, t];
  }
  return undefined;
}

function CaseDetail({ c }: { c: ValidationCase }) {
  const data = useData();
  const [filter, setFilter] = useState('');
  const cf = data.cases.find((x) => x.id === c.case_id);
  const fr = data.fortranRuns.find((x) => x.case_id === c.case_id);
  const cr = data.csharpRuns.find((x) => x.case_id === c.case_id);
  const outs = (c.outputs ?? []).filter((o) => !filter || o.name.includes(filter));
  const hasAngle = (c.outputs ?? []).some((o) => isAngleWindowKey(o.name));
  const usedTols = new Map<string, Tolerance>();
  (c.outputs ?? []).forEach((o) => { const t = toleranceFor(o.name, data.tolerances); if (t) usedTols.set(t[0], t[1]); });
  return (
    <div style={{ padding: '4px 4px 10px' }}>
      <div className="cols-2" style={{ gap: 20 }}>
        <div>
          {cf?.source_note && <p><strong>Why this case:</strong> {cf.source_note}</p>}
          <strong>Inputs</strong>
          <dl className="kv">{Object.entries(cf?.inputs ?? {}).map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{String(v)}</dd></Fragment>)}</dl>
        </div>
        <div>
          <strong>Listing lines changed for this case (Fortran)</strong>
          {fr && fr.substitutions.length ? (
            <table className="data compact" style={{ margin: '4px 0 8px' }}>
              <thead><tr><th>Line</th><th>Listing</th><th>This case</th></tr></thead>
              <tbody>{fr.substitutions.map((s) => (
                <tr key={s.line}><td><a className="mono" href={explorerHref(s.line, undefined, c.case_id)}>{s.line}</a></td>
                  <td className="mono">{s.original.trim()}</td><td className="mono">{s.replaced.trim()}</td></tr>
              ))}</tbody>
            </table>
          ) : <p className="small">None: the listing's own values.</p>}
          <strong>Exit</strong>
          <p className="small mono" style={{ margin: '2px 0 6px' }}>
            Fortran: code {c.exit.fortran.code} ({c.exit.fortran.class}) · C#: code {c.exit.csharp.code} ({c.exit.csharp.class})
          </p>
          {cr?.stderr && <p className="small"><strong>C# message:</strong> <span className="mono">{cr.stderr.trim()}</span></p>}
          {c.discrepancy && (
            <p className="small"><strong>Discrepancy</strong> <span className="badge cat">{c.discrepancy.category}</span> {c.discrepancy.note}</p>
          )}
        </div>
      </div>
      {c.comparison === 'exit_class_only' ? (
        <p className="small"><em>Outputs are not compared value by value for this case: only the exit class is compared.</em></p>
      ) : (
        <>
          {usedTols.size > 0 && (
            <details className="small" style={{ margin: '4px 0' }}>
              <summary>Tolerances used and why</summary>
              <ul>{[...usedTols].map(([p, t]) => <li key={p}><code>{p}</code>: {t.reason}</li>)}</ul>
            </details>
          )}
          {hasAngle && <AngleCaveat />}
          <label className="ctl small">Filter outputs <input type="search" value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="e.g. g1.ke" /></label>
          <span className="small muted"> {outs.length} of {(c.outputs ?? []).length} outputs</span>
          <div className="outputs-box" data-testid={`outputs-${c.case_id}`}>
            <table className="data compact">
              <thead><tr><th>Output</th><th className="num">Fortran</th><th className="num">C#</th><th className="num">abs diff</th><th className="num">rel diff</th><th>Tolerance</th><th>Result</th></tr></thead>
              <tbody>
                {outs.map((o) => (
                  <tr key={o.name} className={o.pass ? '' : 'fail-row'}>
                    <td className="mono">{o.name}{isAngleWindowKey(o.name) && <sup title="Window label caveat: see the note above"> †</sup>}</td>
                    <td className="num">{fmt(o.fortran)}</td>
                    <td className="num">{fmt(o.csharp)}</td>
                    <td className="num">{fmt(o.abs_diff)}</td>
                    <td className="num">{fmt(o.rel_diff)}</td>
                    <td className="mono small">{tolText(o)}</td>
                    <td>{o.pass ? <span className="badge pass">pass</span> : <span className="badge fail">fail</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

export function Validation() {
  const data = useData();
  const route = useRoute();
  const v = data.validation;
  const [kind, setKind] = useState('all');
  const [onlyFail, setOnlyFail] = useState(false);
  const [open, setOpen] = useState<Set<string>>(() => new Set(route.params.get('case') ? [route.params.get('case')!] : []));
  const routeCase = route.params.get('case');
  useEffect(() => {
    if (!routeCase) return;
    setOpen((o) => new Set(o).add(routeCase));
    requestAnimationFrame(() => document.getElementById(`case-${routeCase}`)?.scrollIntoView?.({ block: 'start' }));
  }, [routeCase]);
  const kinds = [...new Set(v.cases.map((c) => c.kind))];
  const rows = v.cases.filter((c) => (kind === 'all' || c.kind === kind) && (!onlyFail || !c.pass));
  const exitOnly = v.cases.filter((c) => c.comparison === 'exit_class_only');
  const toggle = (id: string) => setOpen((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const totalOutputs = v.cases.reduce((a, c) => a + (c.outputs?.length ?? 0), 0);

  return (
    <div className="page">
      <h1>Validation: Fortran against C#, case by case</h1>
      <p className="lede">
        Each test case was run through the original Fortran and through the C# conversion. Every printed output was parsed from both reports
        and compared with a stated tolerance. Results below are read from <code>validation.json</code>, produced by the comparison script.
      </p>
      <div className="cols-2" style={{ alignItems: 'start' }}>
        <div className="card env">
          <strong>Environment</strong>
          <dl className="kv">
            <dt>Fortran</dt><dd>{v.environment.fortran_compiler}</dd>
            <dt>C#</dt><dd>{v.environment.csharp_compiler}</dd>
            <dt>OS</dt><dd>{v.environment.os}</dd>
            <dt>Generated</dt><dd>{v.environment.generated}</dd>
          </dl>
        </div>
        <div className="card">
          <strong>Summary</strong>
          <p style={{ margin: '6px 0' }}>
            {v.environment.counts.cases} cases: <span className="badge pass">{v.environment.counts.passed} passed</span>{' '}
            <span className="badge fail">{v.environment.counts.failed} failed</span>. {totalOutputs} individual outputs compared.
          </p>
          {exitOnly.map((c) => (
            <p key={c.case_id} className="small" data-testid="exit-class-only-note" style={{ margin: 0 }}>
              <code>{c.case_id}</code> is compared on exit class only (Fortran: {c.exit.fortran.class}, C#: {c.exit.csharp.class}),
              not output by output, because the original program fails on this input and produces no complete report to compare against.
              {c.discrepancy && <> Recorded as <span className="badge cat">{c.discrepancy.category}</span>: {c.discrepancy.note}</>}
            </p>
          ))}
        </div>
      </div>

      <div className="filters">
        <label className="ctl">Kind
          <select value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Kind">
            <option value="all">all</option>
            {kinds.map((k) => <option key={k} value={k}>{k}</option>)}
          </select>
        </label>
        <label className="ctl"><input type="checkbox" checked={onlyFail} onChange={(e) => setOnlyFail(e.target.checked)} /> only failures</label>
        <span className="small muted">Showing {rows.length} of {v.cases.length} cases. Discrepancy categories: conversion_defect, numerical_representation, legacy_defect, incomplete_requirement, test_environment.</span>
      </div>

      <table className="data">
        <thead>
          <tr><th></th><th>Case</th><th>Kind</th><th>Exit (Fortran / C#)</th><th className="num">Outputs</th><th className="num">Largest abs diff</th><th>Result</th><th>Discrepancy</th></tr>
        </thead>
        <tbody>
          {rows.map((c) => {
            const isOpen = open.has(c.case_id);
            const n = c.outputs?.length ?? 0;
            const passed = (c.outputs ?? []).filter((o) => o.pass).length;
            return (
              <Fragment key={c.case_id}>
                <tr data-testid="case-row" id={`case-${c.case_id}`} className={`${isOpen ? 'expanded' : ''} ${c.pass ? '' : 'fail-row'}`}>
                  <td><button className="expander" aria-expanded={isOpen} aria-label={`${isOpen ? 'Hide' : 'Show'} outputs for ${c.case_id}`} onClick={() => toggle(c.case_id)}>{isOpen ? '−' : '+'}</button></td>
                  <td className="mono">{c.case_id}</td>
                  <td><span className="badge kind">{c.kind}</span></td>
                  <td className="mono small">{c.exit.fortran.class} / {c.exit.csharp.class}{c.exit.match ? '' : ' (differ)'}</td>
                  <td className="num">{c.comparison === 'exit_class_only' ? 'exit class only' : n === 0 ? 'no outputs printed' : `${passed}/${n}`}</td>
                  <td className="num">{fmt(maxAbsDiff(c))}</td>
                  <td>{c.pass ? <span className="badge pass">pass</span> : <span className="badge fail">fail</span>}</td>
                  <td>{c.discrepancy ? <span className="badge cat">{c.discrepancy.category}</span> : ''}</td>
                </tr>
                {isOpen && <tr className="expanded"><td colSpan={8}><CaseDetail c={c} /></td></tr>}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
