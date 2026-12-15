// Shapes of the pipeline JSON files (see pipeline/README.md).

export type EdgeKind = 'goto' | 'computed_goto' | 'arith_if' | 'do_end' | 'assigned_goto' | string;

export interface FlowEdge { from_line: number; to_label: number; kind: EdgeKind }
export interface FlowCall { name: string; line: number }
export interface FlowRoutine {
  name: string;
  start: number;
  end: number;
  labels: Record<string, number>;
  edges: FlowEdge[];
  calls: FlowCall[];
}
export interface Flow { routines: FlowRoutine[] }

export interface Coverage {
  case_id: string;
  file: string;
  complete: boolean;
  exit_code: number;
  total_source_lines: number;
  lines: Record<string, number>;
}

export interface MappingEntry {
  fortran: { file: string; start: number; end: number };
  csharp: { file: string; start: number; end: number; member: string };
  note?: string;
}

export type OutputValue = number | string | null;
export interface ValidationOutput {
  name: string;
  fortran: OutputValue;
  csharp: OutputValue;
  abs_diff: number | string | null;
  rel_diff: number | string | null;
  tolerance: { abs?: number; rel?: number; exact?: boolean };
  pass: boolean;
}
export interface Discrepancy { category: string; note: string }
export interface ValidationCase {
  case_id: string;
  exit: {
    fortran: { code: number; class: string };
    csharp: { code: number; class: string };
    match: boolean;
  };
  comparison?: string;
  outputs?: ValidationOutput[];
  pass: boolean;
  kind: string;
  discrepancy: Discrepancy | null;
}
export interface Validation {
  environment: {
    fortran_compiler: string;
    csharp_compiler: string;
    os: string;
    generated: string;
    counts: { cases: number; passed: number; failed: number };
  };
  cases: ValidationCase[];
}

export interface Evidence { type: string; ref: string }
export interface Note {
  routine: string;
  start: number;
  end: number;
  kind: 'explanation' | 'finding';
  text: string;
  verified: boolean;
  evidence: Evidence[];
}

export interface CaseFile {
  id: string;
  kind: string;
  comparison?: string;
  inputs: Record<string, number>;
  source_note?: string;
}

export interface Substitution { line: number; original: string; replaced: string }
export interface RunResult {
  case_id: string;
  compiler: string;
  exit_code: number;
  inputs: Record<string, number>;
  outputs: Record<string, OutputValue>;
  stderr: string;
  substitutions: Substitution[];
}

export interface Tolerance { abs?: number; rel?: number; exact?: boolean; reason: string }

export interface DataBundle {
  flow: Flow;
  coverage: Coverage[];
  mapping: MappingEntry[];
  validation: Validation;
  notes: Note[];
  cases: CaseFile[];
  fortranRuns: RunResult[];
  csharpRuns: RunResult[];
  tolerances: Record<string, Tolerance>;
  fortranSource: string;
  fortranFile: string;
  provenance: string;
  transcriptionLog: string;
  csharpSources: Record<string, string>;
}
