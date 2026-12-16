import { Fragment, type ReactNode } from 'react';
import { useData } from '../lib/DataContext';
import { href } from '../lib/router';

interface Row { deliverable: string; demo: ReactNode; adds: string }

export function AssessmentMap() {
  const data = useData();
  const routines = data.flow.routines;
  const edges = routines.reduce((a, r) => a + r.edges.length, 0);
  const calls = routines.reduce((a, r) => a + r.calls.length, 0);
  const findings = data.notes.filter((n) => n.kind === 'finding').length;
  const v = data.validation;
  const categories = [...new Set(v.cases.map((c) => c.discrepancy?.category).filter(Boolean))];

  const rows: Row[] = [
    {
      deliverable: 'Application inventory and build baseline',
      demo: <>The program's origin, licence position and every change needed to compile it (<a href={href('/overview')}>Overview: provenance and transcription log</a>); the exact compiler and flags (<a href={href('/validation')}>Validation: environment</a>).</>,
      adds: 'The same record for each of your programs: source location, compiler and flags, build steps, and what it takes to get a reproducible build.',
    },
    {
      deliverable: 'Dependency and shared-module register',
      demo: <>The call graph between the {routines.length} routines ({calls} call sites) and the COMMON blocks they share, with what each shared variable became in C# (<a href={href('/explorer', { routine: routines[0]?.name })}>Logic explorer: flow diagram</a>; <a href={href('/side-by-side')}>Side by side: COMMON mapping notes</a>).</>,
      adds: 'A register across programs: shared COMMON blocks, include files, libraries and data files, and which programs depend on which.',
    },
    {
      deliverable: 'Logic recovery for agreed programs',
      demo: <>{edges} jumps and DO-loop ends drawn on the source, the lines each test case executed, {data.notes.length} notes tagged verified or unverified, and {findings} findings with evidence (<a href={href('/explorer')}>Logic explorer</a>).</>,
      adds: 'The same execution paths, evidence and open questions for the programs agreed on the call, at the depth agreed for each.',
    },
    {
      deliverable: 'Target design options',
      demo: <>One option worked through: direct conversion to structured C# without GO TO, COMMON replaced by explicit types, and one deliberate behaviour change flagged for approval (<a href={href('/side-by-side')}>Side by side</a>).</>,
      adds: 'Options per program, including keeping some Fortran behind an interface, with the trade-offs of each. The demo shows only the direct-conversion option.',
    },
    {
      deliverable: 'Test baseline and tolerance approach',
      demo: <>{v.environment.counts.cases} cases (normal, boundary, invalid), each output compared with a tolerance whose reason is written down, and every difference classified (<a href={href('/validation')}>Validation</a>).</>,
      adds: 'A baseline built from your own cases and reference results, with tolerances agreed with your engineers rather than chosen by us.',
    },
    {
      deliverable: 'Migration plan with work packages, sequencing and effort ranges',
      demo: <>Not shown directly. The steps of this demo (build, test baseline, logic recovery, conversion, comparison) are the shape of one work package.</>,
      adds: 'Work packages, order and effort ranges for your programs, based on what the inventory and logic recovery find.',
    },
    {
      deliverable: 'Risk register',
      demo: <>{findings} findings in the original code (for example unchecked inputs and an array overrun) and the discrepancy register{categories.length ? <> (category used here: {categories.map((c, i) => <Fragment key={c}>{i > 0 ? ', ' : ''}<code>{c}</code></Fragment>)})</> : null} (<a href={href('/overview')}>Overview: findings</a>; <a href={href('/validation', { })}>Validation</a>).</>,
      adds: 'Risks across the programs: behaviour that must be preserved or approved for change, missing requirements, environment differences, and gaps in test coverage.',
    },
  ];

  return (
    <div className="page">
      <h1>How this maps to the proposed assessment</h1>
      <p className="lede">
        Each step of this demo previews one deliverable of the proposed assessment. The demo covers one small public program; the
        assessment applies the same steps to your programs.
      </p>
      <table className="data">
        <thead><tr><th style={{ width: '22%' }}>Assessment deliverable</th><th style={{ width: '43%' }}>What this demo shows</th><th>What the assessment adds</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.deliverable}><td><strong>{r.deliverable}</strong></td><td>{r.demo}</td><td>{r.adds}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
