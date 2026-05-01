# GSD Plan 04 - Repeated Question Handling

## Objective
Support repeated questions without blocking user, while controlling redundancy and token burn.

## Tasks
1. Normalize and track follow-up question keys in session.
2. Detect exact and near-duplicate repeats.
3. Apply repeat policy:
   - 1st time: normal answer
   - 2nd time: "as mentioned earlier" framing
   - 3rd+ time: short answer + library link

## Success Criteria
- Repeat tracking survives across session saves.
- Repeated-query behavior follows policy with escalating brevity.
- No hard block on repeated asks.
