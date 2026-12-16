// Results of the timed AI conversion run (ai-run/ in the repo), exported by scripts/export_data.sh.
import wholeProgram from '../data/ai-run/whole_program.json';
import func from '../data/ai-run/oracle_func.json';
import nonlin from '../data/ai-run/oracle_nonlin.json';
import decompSolve from '../data/ai-run/oracle_decomp_solve.json';
import trace from '../data/ai-run/oracle_full_precision_trace.json';
import parallel from '../data/ai-run/oracle_parallel.json';
import mutations from '../data/ai-run/mutations.json';
import routineCoverage from '../data/ai-run/routine_coverage.json';
import timing from '../data/ai-run/timing.json';

export interface RoutineCheck { routine: string; trials: number; mismatching_trials: number; rule: string; [k: string]: unknown }
export interface WholeCase {
  case_id: string; kind?: string; source: string; fortran_exit: number; csharp_exit: number; csharp_stderr: string;
  report_text_identical: boolean; values_compared: number; values_failed: number; pass: boolean;
}
export interface AiRunData {
  whole: {
    summary: {
      cases: number; report_text_identical: number; values_compared: number; values_failed: number;
      main_program_coverage: { executable_lines: number; lines_never_run: number[]; branch_points: number; lines_with_an_untaken_branch: number[] };
    };
    cases: WholeCase[];
  };
  routines: RoutineCheck[];
  trace: { cases: number; skipped_array_overrun: number; solves: number; mismatches: number };
  parallel: { fortran_one_caller: { calls: number; wrong: number }; fortran_two_callers: { calls: number; wrong: number }; csharp_two_callers: { calls: number; wrong: number } };
  mutations: {
    planted: number; caught: number; clean_printed_report_check: { cases: number; report_text_identical: number };
    mutations: { id: string; description: string; caught: boolean; failing_checks: string[]; printed_report_check: { cases: number; report_text_identical: number } }[];
  };
  routineCoverage: { executable_lines: number; lines_run: number; branch_outcomes: number; branch_outcomes_taken: number; untaken: { line: number; source: string }[]; compiler: string };
  timing: { stages: { label: string; at: string }[] };
}

export const aiRun: AiRunData = {
  whole: wholeProgram as unknown as AiRunData['whole'],
  routines: [func, nonlin, decompSolve] as unknown as RoutineCheck[],
  trace: trace as unknown as AiRunData['trace'],
  parallel: parallel as unknown as AiRunData['parallel'],
  mutations: mutations as unknown as AiRunData['mutations'],
  routineCoverage: routineCoverage as unknown as AiRunData['routineCoverage'],
  timing: timing as unknown as AiRunData['timing'],
};
