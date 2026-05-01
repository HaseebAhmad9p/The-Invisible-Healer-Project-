# Backend Response Contract Changes

## Chat Response
`ChatNormalResponse` now includes optional:
- `followup_suggestions?: string[]`

## Follow-Up Result
`FollowUpResult` now includes:
- `followup_suggestions: string[]`

## Compatibility
- Existing clients that only read `message` continue to function.
- New clients can consume `followup_suggestions` for chip UX.
