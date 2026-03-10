# GSD Plan 07 - Tests and Verification

## Objective
Run practical verification for backend first pass and document results.

## Tasks
1. Compile backend to catch syntax/import regressions.
2. Run targeted runtime checks for vague/repeat/depth behaviors.
3. Run one-by-one live API verification:
- Case 1 diabetes intake
- answer first 7 symptom questions as `yes`, remaining as `no`
- ask 20-40 follow-up questions one by one
4. Document result and remaining test gaps with actual-vs-expected mapping.

## Success Criteria
- `python -m compileall app` passes.
- Targeted follow-up checks produce expected outputs.
- One-by-one API run is captured as evidence (transcript + summary).
- Implementation docs include evidence and known gaps.
