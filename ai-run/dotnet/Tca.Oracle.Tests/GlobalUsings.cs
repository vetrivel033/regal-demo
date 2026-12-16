global using Xunit;
// The original Fortran keeps its state in COMMON blocks: one copy per process. Two tests calling it at
// once overwrite each other's data (found in this run: 20 FUNC and 78 trace mismatches with parallel tests).
// Oracle calls must be serialised; the C# conversion has no such limit (state object per call).
[assembly: CollectionBehavior(DisableTestParallelization = true)]
