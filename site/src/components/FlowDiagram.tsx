import { blockOf, routineBlocks, type Block } from '../lib/flow';
import type { Coverage, FlowRoutine } from '../lib/types';

interface Props {
  routine: FlowRoutine;
  routines: FlowRoutine[];
  sourceLines: string[];
  coverage?: Coverage; // complete case chosen, or undefined
  selectedLine?: number;
  onSelectLine: (line: number) => void;
  onSelectRoutine: (name: string) => void;
}

const NODE_H = 30;
const GAP = 14;
const NODE_X = 96;
const NODE_W = 236;
const TOP = 8;

const isComment = (s: string) => /^[cC*!]/.test(s);
/** A block falls through to the next unless it ends in an unconditional transfer. */
function fallsThrough(b: Block, src: string[]): boolean {
  for (let l = b.end; l >= b.start; l--) {
    const s = src[l - 1] ?? '';
    if (!s.trim() || isComment(s)) continue;
    const stmt = s.slice(6).trim().toUpperCase();
    return !/^(GO\s*TO\s+\d+|RETURN|STOP|END)$/.test(stmt);
  }
  return true;
}

/** First statement of a block that says something (skips CONTINUE, FORMAT and continuation lines). */
function firstStatement(b: Block, src: string[]): string {
  let fallback = '';
  for (let l = b.start; l <= b.end; l++) {
    const s = src[l - 1] ?? '';
    if (!s.trim() || isComment(s) || (s[5] && s[5] !== ' ' && s[5] !== '0')) continue;
    const stmt = s.slice(6).trim();
    if (!fallback) fallback = stmt;
    if (/^(CONTINUE|FORMAT\b)/i.test(stmt)) continue;
    return stmt;
  }
  return fallback;
}

function blockState(b: Block, cov?: Coverage): 'ran' | 'notrun' | '' {
  if (!cov) return '';
  let exec = false;
  for (let l = b.start; l <= b.end; l++) {
    const c = cov.lines[String(l)];
    if (c === undefined) continue;
    exec = true;
    if (c > 0) return 'ran';
  }
  return exec ? 'notrun' : '';
}

/** Call graph between routines, drawn as layers by call depth from the first routine. */
function CallGraph({ routines, current, onSelect }: { routines: FlowRoutine[]; current: string; onSelect: (n: string) => void }) {
  const depth = new Map<string, number>();
  const root = routines[0]?.name;
  if (root) depth.set(root, 0);
  const queue = root ? [root] : [];
  while (queue.length) {
    const n = queue.shift()!;
    const r = routines.find((x) => x.name === n);
    for (const c of r?.calls ?? []) {
      if (!depth.has(c.name)) { depth.set(c.name, depth.get(n)! + 1); queue.push(c.name); }
    }
  }
  routines.forEach((r) => { if (!depth.has(r.name)) depth.set(r.name, 0); });
  const layers: string[][] = [];
  routines.forEach((r) => { (layers[depth.get(r.name)!] ??= []).push(r.name); });
  const W = 420; const BW = 84; const BH = 24; const LY = 46;
  const pos = new Map<string, { x: number; y: number }>();
  layers.forEach((names, d) => names.forEach((n, i) => {
    const slot = W / names.length;
    pos.set(n, { x: slot * i + slot / 2 - BW / 2, y: 6 + d * LY });
  }));
  const edges: { a: string; b: string }[] = [];
  routines.forEach((r) => r.calls.forEach((c) => {
    if (!edges.some((e) => e.a === r.name && e.b === c.name)) edges.push({ a: r.name, b: c.name });
  }));
  const H = 6 + layers.length * LY;
  return (
    <svg width={W} height={H} className="flow-svg callg" role="img" aria-label="Calls between routines">
      <defs>
        <marker id="cg-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L8,4 L0,8 z" fill="#3d444d" />
        </marker>
      </defs>
      {edges.map((e, i) => {
        const p = pos.get(e.a); const q = pos.get(e.b);
        if (!p || !q) return null;
        if (Math.abs(p.y - q.y) < 1) {
          const [l, r] = p.x < q.x ? [p, q] : [q, p];
          const y = p.y + BH;
          const x1 = p === l ? l.x + BW * 0.75 : r.x + BW * 0.25;
          const x2 = p === l ? r.x + BW * 0.25 : l.x + BW * 0.75;
          return <path key={i} d={`M${x1},${y} C${x1},${y + 16} ${x2},${y + 16} ${x2},${y + 2}`} fill="none" stroke="#3d444d" markerEnd="url(#cg-arrow)" />;
        }
        return <line key={i} x1={p.x + BW / 2} y1={p.y + BH} x2={q.x + BW / 2} y2={q.y - 1} stroke="#3d444d" markerEnd="url(#cg-arrow)" />;
      })}
      {routines.map((r) => {
        const p = pos.get(r.name)!;
        return (
          <g key={r.name} className={`node ${r.name === current ? 'sel' : ''}`} onClick={() => onSelect(r.name)}>
            <title>{`${r.name}: lines ${r.start}–${r.end}`}</title>
            <rect x={p.x} y={p.y} width={BW} height={BH} rx={3} />
            <text x={p.x + BW / 2} y={p.y + 16} textAnchor="middle" fontWeight={r.name === current ? 700 : 400}>{r.name}</text>
          </g>
        );
      })}
    </svg>
  );
}

export function FlowDiagram({ routine, routines, sourceLines, coverage, selectedLine, onSelectLine, onSelectRoutine }: Props) {
  const blocks = routineBlocks(routine);
  const y = (b: Block) => TOP + b.id * (NODE_H + GAP);
  const jumps = routine.edges
    .map((e) => {
      const from = blockOf(blocks, e.from_line);
      const toLine = routine.labels[String(e.to_label)];
      const to = toLine !== undefined ? blockOf(blocks, toLine) : undefined;
      return from && to ? { e, from, to } : undefined;
    })
    .filter((x): x is NonNullable<typeof x> => !!x)
    .sort((a, b) => Math.abs(a.to.id - a.from.id) - Math.abs(b.to.id - b.from.id));
  // lanes to the right of the nodes
  const laneSpans: [number, number][][] = [];
  const laid = jumps.map((j) => {
    const lo = Math.min(j.from.id, j.to.id); const hi = Math.max(j.from.id, j.to.id);
    let lane = 0;
    while (laneSpans[lane]?.some(([a, b]) => !(hi < a || lo > b))) lane++;
    (laneSpans[lane] ??= []).push([lo, hi]);
    return { ...j, lane };
  });
  const lanes = Math.max(laneSpans.length, 1);
  const width = NODE_X + NODE_W + 16 + lanes * 9 + 8;
  const height = TOP + blocks.length * (NODE_H + GAP);
  const selBlock = selectedLine !== undefined ? blockOf(blocks, selectedLine) : undefined;

  return (
    <div>
      <h3 style={{ marginTop: 0 }}>Calls between routines</h3>
      <CallGraph routines={routines} current={routine.name} onSelect={onSelectRoutine} />
      <h3>{routine.name}: blocks and jumps</h3>
      <p className="small muted" style={{ marginBottom: 6 }}>
        One box per block: a block starts at the routine entry or at a label that something jumps to, and shows its first working statement. Grey connectors: fall-through to the next block.
        Right side: <span className="kind-goto">solid red, GO TO and other jumps</span>; <span className="kind-do_end">dashed blue, DO loop to its terminal label</span>.
        Left: subroutine calls. {coverage ? 'Green boxes ran in the chosen case; hatched boxes have code that did not run.' : ''}
      </p>
      <svg width={width} height={height} className="flow-svg" role="img" aria-label={`Flow diagram of ${routine.name}`}>
        <defs>
          <marker id="fd-goto" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="var(--goto)" /></marker>
          <marker id="fd-do" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="var(--doend)" /></marker>
          <marker id="fd-ft" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="#9aa1a9" /></marker>
        </defs>
        {blocks.slice(0, -1).map((b) => fallsThrough(b, sourceLines) && (
          <line key={`ft${b.id}`} x1={NODE_X + 24} y1={y(b) + NODE_H} x2={NODE_X + 24} y2={y(b) + NODE_H + GAP - 1} stroke="#9aa1a9" markerEnd="url(#fd-ft)" />
        ))}
        {laid.map((j, i) => {
          const isDo = j.e.kind === 'do_end';
          const x0 = NODE_X + NODE_W;
          const xl = x0 + 12 + j.lane * 9;
          const y1 = y(j.from) + NODE_H / 2 + (isDo ? -5 : 5);
          const y2 = y(j.to) + NODE_H / 2 + (isDo ? -5 : 5);
          return (
            <path key={i} d={`M${x0},${y1} H${xl} V${y2} H${x0 + 1}`} fill="none"
              stroke={isDo ? 'var(--doend)' : 'var(--goto)'} strokeWidth={1.4} strokeDasharray={isDo ? '4 3' : undefined}
              markerEnd={`url(#${isDo ? 'fd-do' : 'fd-goto'})`}>
              <title>{`line ${j.e.from_line} → label ${j.e.to_label} (${j.e.kind})`}</title>
            </path>
          );
        })}
        {blocks.map((b) => {
          const calls = routine.calls.filter((c) => c.line >= b.start && c.line <= b.end);
          const st = blockState(b, coverage);
          const stmt = firstStatement(b, sourceLines);
          return (
            <g key={b.id} className={`node ${st} ${selBlock?.id === b.id ? 'sel' : ''}`} onClick={() => onSelectLine(b.start)}>
              <title>{`Lines ${b.start}–${b.end}${b.label !== undefined ? `, label ${b.label}` : ''}: ${stmt}`}</title>
              <rect x={NODE_X} y={y(b)} width={NODE_W} height={NODE_H} rx={3} />
              <text x={NODE_X + 6} y={y(b) + 19}>
                <tspan fontWeight={700} fill={b.label !== undefined ? 'var(--goto)' : '#3d444d'}>{b.label !== undefined ? `${b.label}` : 'entry'}</tspan>
                <tspan fill="#5e6671">{` L${b.start}–${b.end} `}</tspan>
                <tspan>{stmt.length > 15 ? `${stmt.slice(0, 14)}…` : stmt}</tspan>
              </text>
              {calls.length > 0 && (
                <g>
                  <line x1={NODE_X - 4} y1={y(b) + NODE_H / 2} x2={NODE_X} y2={y(b) + NODE_H / 2} stroke="#3d444d" />
                  <text x={NODE_X - 6} y={y(b) + 19} textAnchor="end" fill="#1d4f7c" style={{ cursor: 'pointer' }}
                    onClick={(ev) => { ev.stopPropagation(); onSelectRoutine(calls[0].name); }}>
                    {[...new Set(calls.map((c) => c.name))].join(', ')}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
