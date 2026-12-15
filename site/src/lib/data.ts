// Loads the exported pipeline files (site/src/data, written by scripts/export_data.sh).
import type {
  CaseFile, Coverage, DataBundle, Flow, MappingEntry, Note, RunResult, Tolerance, Validation,
} from './types';
import flow from '../data/flow.json';
import mapping from '../data/mapping.json';
import validation from '../data/validation.json';
import notes from '../data/notes.json';
import tolerances from '../data/tolerances.json';
import fortranSource from '../data/source/tca_program1.f?raw';
import provenance from '../data/source/PROVENANCE.md?raw';
import transcriptionLog from '../data/source/TRANSCRIPTION_LOG.md?raw';

const coverageFiles = import.meta.glob('../data/coverage/*.json', { eager: true, import: 'default' });
const caseFiles = import.meta.glob('../data/cases/*.json', { eager: true, import: 'default' });
const fortranRunFiles = import.meta.glob('../data/fortran/*.json', { eager: true, import: 'default' });
const csharpRunFiles = import.meta.glob('../data/csharp/*.json', { eager: true, import: 'default' });
const csharpSrcFiles = import.meta.glob('../data/csharp_src/*.cs', {
  eager: true, import: 'default', query: '?raw',
});

const sortedValues = <T,>(files: Record<string, unknown>): T[] =>
  Object.keys(files).sort().map((k) => files[k] as T);

const csharpSources: Record<string, string> = {};
for (const [path, text] of Object.entries(csharpSrcFiles)) {
  // file name encodes the repo path with "__" for "/"
  const name = path.split('/').pop()!.replace(/__/g, '/');
  csharpSources[name] = text as string;
}

const mappingList = mapping as unknown as MappingEntry[];

export const data: DataBundle = {
  flow: flow as unknown as Flow,
  coverage: sortedValues<Coverage>(coverageFiles),
  mapping: mappingList,
  validation: validation as unknown as Validation,
  notes: notes as unknown as Note[],
  cases: sortedValues<CaseFile>(caseFiles),
  fortranRuns: sortedValues<RunResult>(fortranRunFiles),
  csharpRuns: sortedValues<RunResult>(csharpRunFiles),
  tolerances: tolerances as unknown as Record<string, Tolerance>,
  fortranSource,
  fortranFile: mappingList[0]?.fortran.file ?? 'source/original/tca_program1.f',
  provenance,
  transcriptionLog,
  csharpSources,
};
