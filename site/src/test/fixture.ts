// Synthetic data with distinctive values, so tests can tell data from hard-coded text.
import type { DataBundle } from '../lib/types';

const src = [
  'C     FIXTURE PROGRAM',                 // 1
  '      IMPLICIT REAL*8 (A-H,O-Z)',       // 2
  '      N1=20',                           // 3
  '      GO TO (10,20,30), K',             // 4  computed goto
  '   10 X=1.D0',                          // 5
  '      IF (X) 20,30,30',                 // 6  arithmetic if
  '   20 X=2.D0',                          // 7
  '      DO 30 I=1,3',                     // 8
  '   30 CONTINUE',                        // 9
  '      CALL SUB',                        // 10
  '      Y=X/2',                           // 11
  '      STOP',                            // 12
  '      END',                             // 13
  '      SUBROUTINE SUB',                  // 14
  '      Z=0',                             // 15
  '      IF (Z.GT.1) GO TO 40',            // 16
  '      Z=1',                             // 17
  '   40 RETURN',                          // 18
  '      END',                             // 19
].join('\n');

export const fixture: DataBundle = {
  flow: {
    routines: [
      {
        name: 'MAIN', start: 2, end: 13,
        labels: { '10': 5, '20': 7, '30': 9 },
        edges: [
          { from_line: 4, to_label: 10, kind: 'computed_goto' },
          { from_line: 4, to_label: 20, kind: 'computed_goto' },
          { from_line: 4, to_label: 30, kind: 'computed_goto' },
          { from_line: 6, to_label: 20, kind: 'arith_if' },
          { from_line: 6, to_label: 30, kind: 'arith_if' },
          { from_line: 8, to_label: 30, kind: 'do_end' },
        ],
        calls: [{ name: 'SUB', line: 10 }],
      },
      {
        name: 'SUB', start: 14, end: 19,
        labels: { '40': 18 },
        edges: [{ from_line: 16, to_label: 40, kind: 'goto' }],
        calls: [],
      },
    ],
  },
  coverage: [
    { case_id: 'case_alpha', file: 'f.f', complete: true, exit_code: 0, total_source_lines: 19,
      lines: { '3': 1, '4': 1, '5': 1, '6': 1, '7': 0, '8': 1, '10': 1, '11': 0, '12': 1, '15': 4, '16': 4, '17': 4, '18': 4 } },
    { case_id: 'case_beta', file: 'f.f', complete: true, exit_code: 0, total_source_lines: 19,
      lines: { '3': 1, '4': 1, '5': 0, '6': 0, '7': 3, '8': 1, '10': 1, '11': 0, '12': 1, '15': 2, '16': 2, '17': 0, '18': 2 } },
    { case_id: 'case_gamma', file: 'f.f', complete: false, exit_code: -11, total_source_lines: 19,
      lines: { '3': 0, '4': 0, '5': 0, '6': 0, '7': 5, '8': 0, '10': 0, '11': 7, '12': 0, '15': 0, '16': 0, '17': 0, '18': 0 } },
  ],
  mapping: [
    { fortran: { file: 'src/f.f', start: 3, end: 3 }, csharp: { file: 'cs/A.cs', start: 2, end: 3, member: 'A.Inputs' }, note: 'Inputs become a record.' },
    { fortran: { file: 'src/f.f', start: 4, end: 9 }, csharp: { file: 'cs/A.cs', start: 5, end: 7, member: 'A.Loop' } },
  ],
  validation: {
    environment: {
      fortran_compiler: 'gfortran FIXTURE-VERSION-Q; flags: -std=legacy -O0',
      csharp_compiler: '.NET SDK FIXTURE-SDK-Z',
      os: 'FixtureOS 4.2',
      generated: '2031-07-04T00:00:00+00:00',
      counts: { cases: 3, passed: 2, failed: 1 },
    },
    cases: [
      { case_id: 'case_alpha', kind: 'normal', pass: true, discrepancy: null,
        exit: { fortran: { code: 0, class: 'ok' }, csharp: { code: 0, class: 'ok' }, match: true },
        outputs: [
          { name: 'g1.max_kinematic_error_s', fortran: 3.1415926, csharp: 3.1415926, abs_diff: 0, rel_diff: 0, tolerance: { abs: 5e-8, rel: 1e-9 }, pass: true },
          { name: 'g0.angle[-0.5]', fortran: 8.7654321, csharp: 8.7654321, abs_diff: 0, rel_diff: 0, tolerance: { abs: 5e-8, rel: 1e-9 }, pass: true },
        ] },
      { case_id: 'case_delta', kind: 'normal', pass: true, discrepancy: null,
        exit: { fortran: { code: 0, class: 'ok' }, csharp: { code: 0, class: 'ok' }, match: true }, outputs: [] },
      { case_id: 'case_beta', kind: 'boundary', pass: true, discrepancy: null,
        exit: { fortran: { code: 0, class: 'ok' }, csharp: { code: 0, class: 'ok' }, match: true },
        outputs: [
          { name: 'g1.max_kinematic_error_s', fortran: 2.7182818, csharp: 2.7182818, abs_diff: 0, rel_diff: 0, tolerance: { abs: 5e-8, rel: 1e-9 }, pass: true },
        ] },
      { case_id: 'case_gamma', kind: 'invalid', comparison: 'exit_class_only', pass: false,
        exit: { fortran: { code: -11, class: 'crash' }, csharp: { code: 2, class: 'error' }, match: false },
        discrepancy: { category: 'legacy_defect', note: 'Fixture overrun note.' } },
    ],
  },
  notes: [
    { routine: 'MAIN', start: 3, end: 6, kind: 'explanation', text: 'Sets inputs and branches three ways.', verified: true,
      evidence: [{ type: 'source', ref: 'f.f:L3-L6' }, { type: 'coverage', ref: 'case_alpha:L4=1' }] },
    { routine: 'MAIN', start: 4, end: 4, kind: 'finding', text: 'Computed jump has no default branch.', verified: true,
      evidence: [{ type: 'source', ref: 'f.f:L4-L4' }] },
    { routine: 'MAIN', start: 3, end: 3, kind: 'finding', text: 'The listing hard-codes FIXTURE-VALUE-N. With it the program gives 3.1415926 matching the report, so the example is reproduced.', verified: true,
      evidence: [{ type: 'source', ref: 'f.f:L3-L3' }, { type: 'case', ref: 'case_alpha:g1.max_kinematic_error_s' }] },
    { routine: 'MAIN', start: 11, end: 11, kind: 'explanation', text: 'Drafted guess about the halving.', verified: false,
      evidence: [{ type: 'source', ref: 'f.f:L11-L11' }] },
    { routine: 'MAIN', start: 7, end: 7, kind: 'finding', text: 'Window labels divide by a constant. They are wrong for other ratios.', verified: true,
      evidence: [{ type: 'source', ref: 'f.f:L7-L7' }] },
  ],
  cases: [
    { id: 'case_alpha', kind: 'normal', inputs: { n1: 20, rmpg: 2 }, source_note: 'Report text: crossed axes → 9.9 arc s' },
    { id: 'case_beta', kind: 'boundary', inputs: { n1: 23, rmpg: 1.5 }, source_note: 'Report text: intersected → 6.6 arc s' },
    { id: 'case_gamma', kind: 'invalid', comparison: 'exit_class_only', inputs: { n1: 20, rmpg: 2 }, source_note: 'tiny step' },
  ],
  fortranRuns: [
    { case_id: 'case_alpha', compiler: 'g', exit_code: 0, inputs: {}, outputs: { 'g1.max_kinematic_error_s': 3.1415926 }, stderr: '', substitutions: [] },
    { case_id: 'case_beta', compiler: 'g', exit_code: 0, inputs: {}, outputs: { 'g1.max_kinematic_error_s': 2.7182818 }, stderr: '',
      substitutions: [{ line: 3, original: '      N1=20', replaced: '      N1=23' }] },
    { case_id: 'case_gamma', compiler: 'g', exit_code: -11, inputs: {}, outputs: {}, stderr: '', substitutions: [] },
  ],
  csharpRuns: [
    { case_id: 'case_alpha', compiler: 'n', exit_code: 0, inputs: {}, outputs: { 'g1.max_kinematic_error_s': 3.1415926 }, stderr: '', substitutions: [] },
    { case_id: 'case_beta', compiler: 'n', exit_code: 0, inputs: {}, outputs: { 'g1.max_kinematic_error_s': 2.7182818 }, stderr: '', substitutions: [] },
    { case_id: 'case_gamma', compiler: 'n', exit_code: 2, inputs: {}, outputs: {}, stderr: 'ERROR: fixture', substitutions: [] },
  ],
  tolerances: {
    '*.max_kinematic_error_s': { abs: 5e-8, rel: 1e-9, reason: 'Fixture tolerance reason.' },
  },
  fortranSource: src,
  fortranFile: 'src/f.f',
  provenance: '# Provenance\n\nFixture provenance text.',
  transcriptionLog: '# Transcription log\n\nFixture log.',
  csharpSources: { 'cs/A.cs': 'namespace A;\npublic record Inputs(int N1);\n\npublic class Loop {\n  void Run() {\n  }\n}\n' },
};
