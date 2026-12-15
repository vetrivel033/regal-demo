import type { FlowEdge, FlowRoutine } from './types';

export const EDGE_KIND_LABEL: Record<string, string> = {
  goto: 'GO TO',
  computed_goto: 'computed GO TO',
  arith_if: 'arithmetic IF',
  do_end: 'DO loop end',
  assigned_goto: 'assigned GO TO',
};

export function labelLine(r: FlowRoutine, label: number | string): number | undefined {
  return r.labels[String(label)];
}

/** Every edge whose target is `label` (all kinds: GO TO, computed GO TO, arithmetic IF, DO end...). */
export function jumpsInto(r: FlowRoutine, label: number | string): FlowEdge[] {
  const l = Number(label);
  return r.edges.filter((e) => e.to_label === l).sort((a, b) => a.from_line - b.from_line);
}

/** Sorted label lines of a routine. */
export function labelLines(r: FlowRoutine): { label: number; line: number }[] {
  return Object.entries(r.labels)
    .map(([label, line]) => ({ label: Number(label), line }))
    .sort((a, b) => a.line - b.line);
}

/** The block that starts at a label runs until the line before the next label (or routine end). */
export function blockRange(r: FlowRoutine, label: number | string): [number, number] | undefined {
  const start = labelLine(r, label);
  if (start === undefined) return undefined;
  const next = labelLines(r).find((x) => x.line > start);
  return [start, next ? next.line - 1 : r.end];
}

/** Edges leaving the block that starts at `label`. */
export function jumpsOut(r: FlowRoutine, label: number | string): FlowEdge[] {
  const range = blockRange(r, label);
  if (!range) return [];
  return r.edges
    .filter((e) => e.from_line >= range[0] && e.from_line <= range[1])
    .sort((a, b) => a.from_line - b.from_line);
}

export interface Arrow { edge: FlowEdge; from: number; to: number; lane: number }

/** Assigns each edge a gutter lane so arrows whose spans overlap do not share a lane. */
export function layoutArrows(r: FlowRoutine): { arrows: Arrow[]; lanes: number } {
  const items = r.edges
    .map((edge) => ({ edge, from: edge.from_line, to: labelLine(r, edge.to_label) ?? edge.from_line }))
    .sort((a, b) => Math.abs(a.to - a.from) - Math.abs(b.to - b.from) || a.from - b.from);
  const laneSpans: [number, number][][] = [];
  const arrows: Arrow[] = [];
  for (const it of items) {
    const lo = Math.min(it.from, it.to);
    const hi = Math.max(it.from, it.to);
    let lane = 0;
    while (laneSpans[lane]?.some(([a, b]) => !(hi < a || lo > b))) lane++;
    (laneSpans[lane] ??= []).push([lo, hi]);
    arrows.push({ ...it, lane });
  }
  return { arrows, lanes: laneSpans.length };
}

export interface Block { id: number; start: number; end: number; label?: number }

/**
 * Splits a routine into blocks at labels that something jumps to (the nodes of the flow diagram).
 * Labels nothing jumps to (FORMAT statements) do not start a block.
 */
export function routineBlocks(r: FlowRoutine): Block[] {
  const targets = labelLines(r).filter((l) => r.edges.some((e) => e.to_label === l.label));
  const starts = [r.start, ...targets.map((l) => l.line).filter((l) => l > r.start)];
  const uniq = [...new Set(starts)].sort((a, b) => a - b);
  const byLine = new Map(targets.map((l) => [l.line, l.label]));
  return uniq.map((s, i) => ({
    id: i,
    start: s,
    end: i + 1 < uniq.length ? uniq[i + 1] - 1 : r.end,
    label: byLine.get(s),
  }));
}

export function blockOf(blocks: Block[], line: number): Block | undefined {
  return blocks.find((b) => line >= b.start && line <= b.end);
}

export function routineOfLine(routines: FlowRoutine[], line: number): FlowRoutine | undefined {
  return routines.find((r) => line >= r.start && line <= r.end);
}

/** Display range: from the line after the previous routine ends (so header comments show). */
export function displayRange(routines: FlowRoutine[], r: FlowRoutine): [number, number] {
  const sorted = [...routines].sort((a, b) => a.start - b.start);
  const i = sorted.findIndex((x) => x.name === r.name);
  const start = i <= 0 ? 1 : sorted[i - 1].end + 1;
  return [start, r.end];
}
