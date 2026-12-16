import type { ReactNode } from 'react';
import { aiRun as defaultRun, type AiRunData } from '../lib/aiRun';
import { useData } from '../lib/DataContext';
import { href } from '../lib/router';

type Who = 'ai' | 'original' | 'people';
const WHO_LABEL: Record<Who, string> = { ai: 'AI does it', original: 'The original program decides', people: 'Engineers decide' };

interface Stage { n: number; title: string; who: Who[]; what: string; proves: string; result: ReactNode; see: { label: string; path: string }[] }

const nf = (n: number) => n.toLocaleString('en-US');

export function HowItWorks({ run = defaultRun }: { run?: AiRunData }) {
  const data = useData();
  const v = data.validation;
  const gotos = data.flow.routines.reduce((a, r) => a + r.edges.filter((e) => e.kind === 'goto' || e.kind === 'computed_goto' || e.kind === 'arith_if').length, 0);
  const verified = data.notes.filter((n) => n.verified).length;
  const findings = data.notes.filter((n) => n.kind === 'finding').length;
  const routineTrials = run.routines.reduce((a, r) => a + r.trials, 0);
  const routineMismatches = run.routines.reduce((a, r) => a + r.mismatching_trials, 0);
  const w = run.whole.summary;

  const stages: Stage[] = [
    {
      n: 1, title: 'Understand the old code', who: ['ai', 'people'],
      what: 'AI reads the Fortran and writes a plain-English note for each part: what it calculates, where each GOTO jumps, and what looks wrong. Every note points to the exact source lines.',
      proves: 'The logic can be recovered and explained before anything is converted. Notes stay marked unverified until checked against the code and a real run.',
      result: <>{data.notes.length} notes, {verified} verified against evidence; {gotos} jumps mapped</>,
      see: [{ label: 'Logic explorer', path: '/explorer' }],
    },
    {
      n: 2, title: 'Run the original', who: ['original'],
      what: `The original Fortran is compiled as it is and run on test cases: normal inputs, edge cases and bad inputs. Its answers become the reference.`,
      proves: 'There is a fixed "right answer" for every case, taken from the program Regal already trusts, not from anyone\'s opinion.',
      result: <>{v.environment.counts.cases} test cases; {v.environment.fortran_compiler}</>,
      see: [{ label: 'Validation', path: '/validation' }],
    },
    {
      n: 3, title: 'Convert to C#', who: ['ai'],
      what: 'AI writes the C# version, line range by line range, following written rules: same precision, same order of arithmetic, every GOTO replaced by a structured loop or exit, and no formula "improved".',
      proves: 'Every piece of new code can be traced back to the Fortran it replaces.',
      result: <>{data.mapping.length} Fortran ranges mapped to C#; a second, fresh conversion on the AI run page</>,
      see: [{ label: 'Side by side', path: '/side-by-side' }, { label: 'AI run', path: '/ai-run' }],
    },
    {
      n: 4, title: 'Check against the original', who: ['original'],
      what: 'Both versions get the same inputs and the answers are compared by a script: every printed value, and in the AI run every routine bit for bit against the original running live. Bugs were planted on purpose to prove the check catches them.',
      proves: 'The conversion gives the same answers. Nothing is judged by AI; the original program is the judge.',
      result: <>{v.environment.counts.passed} of {v.environment.counts.cases} cases match; {nf(routineMismatches)} mismatches in {nf(routineTrials)} routine calls; {run.mutations.caught} of {run.mutations.planted} planted bugs caught; {w.report_text_identical} of {w.cases} reports identical</>,
      see: [{ label: 'Validation', path: '/validation' }, { label: 'AI run', path: '/ai-run' }],
    },
    {
      n: 5, title: 'Review and decide', who: ['people'],
      what: 'Every difference is sorted: conversion mistake, rounding, a bug in the original, an unclear requirement, or a setup issue. Engineers review the evidence and decide anything that changes behaviour.',
      proves: 'No engineering formula changes without Regal\'s approval, even where the original looks wrong.',
      result: <>{findings} findings in the original for engineers to rule on; review not yet done</>,
      see: [{ label: 'Overview: findings', path: '/overview' }, { label: 'Assessment map', path: '/assessment' }],
    },
  ];

  return (
    <div className="page">
      <h1>How it works: from old Fortran to checked C#</h1>
      <p className="lede">
        A worked example on a public 1988 NASA gear program (not Regal Rexnord code). AI does the reading and the writing.
        The original program decides whether the new code is right. Engineers decide anything that changes behaviour.
      </p>

      <ol className="chevrons" data-testid="chevrons" aria-label="Stages">
        {stages.map((s) => (
          <li key={s.n} className="chev">
            <a href={`#stage-${s.n}`} onClick={(e) => { e.preventDefault(); document.getElementById(`stage-${s.n}`)?.scrollIntoView({ behavior: 'smooth' }); }}>
              <span className="chev-n">{s.n}</span>
              <span className="chev-t">{s.title}</span>
              <span className="chev-who">{s.who.map((x) => <span key={x} className={`who who-${x}`}>{WHO_LABEL[x]}</span>)}</span>
            </a>
          </li>
        ))}
      </ol>

      <div className="legend-who">
        <span className="who who-ai">AI does it</span> reads, explains and writes code
        <span className="who who-original">The original program decides</span> its answers are the reference
        <span className="who who-people">Engineers decide</span> anything that changes behaviour
      </div>

      <div className="stages" data-testid="stages">
        {stages.map((s) => (
          <section key={s.n} id={`stage-${s.n}`} className="stage">
            <div className="stage-head">
              <span className="chev-n">{s.n}</span>
              <h2>{s.title}</h2>
              <span className="chev-who">{s.who.map((x) => <span key={x} className={`who who-${x}`}>{WHO_LABEL[x]}</span>)}</span>
            </div>
            <div className="stage-body">
              <div><h3>What happens</h3><p>{s.what}</p></div>
              <div><h3>What it shows</h3><p>{s.proves}</p></div>
              <div className="stage-result"><h3>In this example</h3><p data-testid={`result-${s.n}`}>{s.result}</p>
                <p className="small">See it: {s.see.map((x, i) => <span key={x.path}>{i > 0 ? ' · ' : ''}<a href={href(x.path)}>{x.label}</a></span>)}</p></div>
            </div>
          </section>
        ))}
      </div>

      <p className="callout">
        Every number on this site comes from running the programs; nothing is typed by hand. This is a demonstration of method on public code,
        not a claim of prior Fortran migration work.
      </p>
    </div>
  );
}
