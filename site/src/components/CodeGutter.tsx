import { layoutArrows } from '../lib/flow';
import type { FlowRoutine } from '../lib/types';

export const ROW = 20;
const LANE = 8;

export function gutterWidth(r: FlowRoutine): number {
  return 16 + layoutArrows(r).lanes * LANE;
}

interface Props { routine: FlowRoutine; firstLine: number; lineCount: number; selectedLabel?: number; selectedLine?: number }

/** Jump arrows drawn in the gutter beside the source: from the jumping line to the label line. */
export function CodeGutter({ routine, firstLine, lineCount, selectedLabel, selectedLine }: Props) {
  const { arrows } = layoutArrows(routine);
  const W = gutterWidth(routine);
  const yc = (line: number) => (line - firstLine) * ROW + ROW / 2;
  const anySel = selectedLabel !== undefined || selectedLine !== undefined;
  return (
    <svg className="gutter-svg" width={W} height={lineCount * ROW} aria-hidden="true">
      <defs>
        <marker id="g-goto" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="var(--goto)" /></marker>
        <marker id="g-do" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="var(--doend)" /></marker>
      </defs>
      {arrows.map((a, i) => {
        const isDo = a.edge.kind === 'do_end';
        const hot = (selectedLabel !== undefined && a.edge.to_label === selectedLabel)
          || (selectedLine !== undefined && (a.from === selectedLine || a.to === selectedLine));
        const x = W - 8 - a.lane * LANE;
        const y1 = yc(a.from) + (isDo ? -3 : 3);
        const y2 = yc(a.to) + (isDo ? -3 : 3);
        return (
          <g key={i} opacity={!anySel || hot ? 1 : 0.35}>
            <circle cx={W - 3} cy={y1} r={2} fill={isDo ? 'var(--doend)' : 'var(--goto)'} />
            <path d={`M${W - 3},${y1} H${x} V${y2} H${W - 2}`} fill="none"
              stroke={isDo ? 'var(--doend)' : 'var(--goto)'} strokeWidth={hot ? 2.4 : 1.4}
              strokeDasharray={isDo ? '3 2' : undefined} markerEnd={`url(#${isDo ? 'g-do' : 'g-goto'})`} />
          </g>
        );
      })}
    </svg>
  );
}
