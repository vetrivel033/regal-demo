import { Markdown } from '../components/Markdown';
import { useData } from '../lib/DataContext';
import { firstSentence, fmt, reportValueFromNote } from '../lib/format';
import { explorerHref, href } from '../lib/router';

const ANCHOR_KEY = 'g1.max_kinematic_error_s';
const ANGLE_KEY = 'g1.misalignment_arcmin';

export function Overview() {
  const data = useData();
  const v = data.validation;
  const anchors = data.cases.filter((c) => reportValueFromNote(c.source_note) !== undefined);
  const findings = data.notes.filter((n) => n.kind === 'finding').sort((a, b) => a.start - b.start);
  const verified = data.notes.filter((n) => n.verified).length;
  const totalOutputs = v.cases.reduce((a, c) => a + (c.outputs?.length ?? 0), 0);
  const runOf = (runs: typeof data.fortranRuns, id: string) => runs.find((r) => r.case_id === id);
  const explainingFinding = (caseId: string) =>
    data.notes.find((n) => n.kind === 'finding' && n.evidence.some((e) => e.type === 'case' && e.ref.startsWith(`${caseId}:`)));

  return (
    <div className="page">
      <h1>Recovering the logic of a legacy Fortran program and checking a C# conversion against it</h1>
      <p className="lede">
        A worked example on real, public engineering code: NASA CR-4135 Program I (Litvin and Zhang, 1988), which computes the
        kinematic (transmission) error of a crowned spur pinion meshing with an involute gear, with optional axis misalignment.
      </p>

      <div className="cols-2" style={{ alignItems: 'start' }}>
        <div>
          <h2 style={{ marginTop: 0.6 + 'em' }}>Scope, stated plainly</h2>
          <ul className="scope">
            <li>The code is public. The report's distribution statement is <em>Unclassified – Unlimited</em>; provenance and the transcription log are below.</li>
            <li>It is not Regal Rexnord code and has no connection to Regal Rexnord.</li>
            <li>Every result on this site is precomputed. We ran the original Fortran ({v.environment.fortran_compiler}) and the C# conversion
              ({v.environment.csharp_compiler}) on each test case, recorded which lines executed, and compared the outputs. Nothing runs live.</li>
            <li>The C# conversion was written by an AI coding agent (Claude), not by hand. It was checked by running the original Fortran on the same inputs and comparing the answers; no AI judged the results.</li>
            <li>The plain-English notes were drafted with AI help. Each one is tagged <span className="badge verified">Verified</span> (checked against the code and
              execution evidence) or <span className="badge unverified">Unverified</span>; {verified} of {data.notes.length} are verified.</li>
            <li>This is a demonstration of method. It is not a claim of prior Fortran migration work.</li>
            <li>C# on .NET was chosen over VB.NET as the more common target; the target language is still open.</li>
          </ul>
        </div>
        <div>
          <h2 style={{ marginTop: 0.6 + 'em' }}>Headline results</h2>
          <table className="data" data-testid="anchors">
            <thead>
              <tr><th>Report example</th><th className="num">Report (arc s)</th><th className="num">Fortran</th><th className="num">C#</th></tr>
            </thead>
            <tbody>
              {anchors.map((c) => {
                const f = runOf(data.fortranRuns, c.id);
                const cs = runOf(data.csharpRuns, c.id);
                
                return (
                  <tr key={c.id}>
                    <td>
                      <span className="mono small">{c.id}</span>
                      <div className="small muted">{c.source_note}</div>
                      <div className="small muted">Misalignment block: {fmt(f?.outputs[ANGLE_KEY])} arc min</div>
                    </td>
                    <td className="num">{reportValueFromNote(c.source_note)}</td>
                    <td className="num">{fmt(f?.outputs[ANCHOR_KEY])}</td>
                    <td className="num">{fmt(cs?.outputs[ANCHOR_KEY])}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {anchors.map((c) => explainingFinding(c.id)).filter((x, i, a) => x && a.indexOf(x) === i).map((fx) => fx && (
            <p key={`${fx.start}-${fx.end}`} className="small" style={{ marginTop: 6 }}>
              Report values are given to one decimal; the listing reproduces them (<a href={explorerHref(fx.start, fx.routine)}>finding at lines {fx.start}–{fx.end}</a>). {fx.text}
            </p>
          ))}
          <p data-testid="validation-counts" style={{ marginTop: 10 }}>
            <strong>{v.environment.counts.cases} cases</strong> run through both programs:{' '}
            <span className="badge pass">{v.environment.counts.passed} passed</span>{' '}
            <span className="badge fail">{v.environment.counts.failed} failed</span>; {totalOutputs} outputs compared.{' '}
            <a href={href('/validation')}>See validation</a>.
          </p>
          {v.cases.filter((c) => !c.pass).map((c) => (
            <p key={c.case_id} className="small" data-testid="failed-case" style={{ marginTop: 4 }}>
              Failed: <a href={href('/validation', { case: c.case_id })} className="mono">{c.case_id}</a>
              {c.discrepancy ? <>, category <span className="badge cat">{c.discrepancy.category}</span>. {c.discrepancy.note}</> : null}
            </p>
          ))}
        </div>
      </div>

      <h2>Findings in the original program ({findings.length})</h2>
      <ol data-testid="findings" className="findings">
        {findings.map((n, i) => (
          <li key={i} style={{ marginBottom: 4 }}>
            <a href={explorerHref(n.start, n.routine)} className="mono">{n.routine} L{n.start}{n.end !== n.start ? `–${n.end}` : ''}</a>{' '}
            {firstSentence(n.text)}
          </li>
        ))}
      </ol>

      <h2>What is on each page</h2>
      <ul>
        <li><a href={href('/explorer')}>Logic explorer</a>: the Fortran source with jumps drawn as arrows, a flow diagram per routine, the lines each test case executed, and the notes.</li>
        <li><a href={href('/side-by-side')}>Side by side</a>: Fortran and C# linked range by range, with notes on each conversion decision.</li>
        <li><a href={href('/validation')}>Validation</a>: every case, every output, both programs, tolerance and result.</li>
        <li><a href={href('/assessment')}>Assessment map</a>: how each step here corresponds to a deliverable of the proposed assessment.</li>
      </ul>

      <h2>Source and provenance</h2>
      <details className="doc">
        <summary>Provenance (source/PROVENANCE.md)</summary>
        <Markdown text={data.provenance} />
      </details>
      <details className="doc">
        <summary>Transcription log (source/TRANSCRIPTION_LOG.md)</summary>
        <Markdown text={data.transcriptionLog} />
      </details>
    </div>
  );
}
