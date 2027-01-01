# 15-04 — Live question-and-answer workspace

## Outcome

Applied the user's screenshot of the illustrative interview to the real `/chat` workspace:

- Near-black framed canvas, thin dividers, narrow icon rail and small live conversation header.
- Right-aligned rectangular user messages; open assistant text beside a square lavender icon and assistant name.
- Full-width scrollable transcript and bottom-pinned rectangular composer with arrow send control. Empty state uses the same workspace.
- History/library drawer retains saved-chat search, switching, rename/pin/delete, account controls and the full library. Escape closes it and focus returns to the history control.
- Actual questionnaires use rectangular answer chips, labelled numeric/text inputs and understated progress. Questions now render after preceding messages.
- Yes/No/Not sure questions expose the same existing valid answers as structured follow-up suggestions. No invented age bands, new clinical questions or changed scoring.
- Pending answer/action buttons and empty send are disabled. Retry, stop, edit, regenerate, citations, recommendation panels and overlays remain connected.
- Removed nonfunctional attachment/voice placeholders from the composer; copy-message remains functional.
- Escaped quotes in generated message HTML and added safe bold formatting to display question headings without Markdown markers.
- Scoped presentation to the interview variant; catalog and landing layouts remain independent. Added responsive rail, safe-area composer spacing, focus styles and reduced-motion behavior.

## Verification

- All 23 backend tests passed. Guided interview assertions now verify quick replies for all questions across condition and symptom tracks.
- Production chatbot build passed; pre-existing Browserslist age/bundle-size warnings remain.
- Targeted lint on all six changed TSX files passed. A newly surfaced focus-cleanup ref warning was fixed and the layout was linted again successfully.
- Server-side render checks passed for the actual SessionShell/ChatWindow/AuthProvider components: navigation labels, input label, live header, three real quick replies, disabled pending controls, disabled empty send, chronological questionnaire and progress/input accessibility.
- Generated-message checks confirm bold headings and escaped script/quoted-attribute payloads.
- Diff whitespace check passed.
- Browser access host remains unavailable. Actual browser pixels, responsive geometry and live click/focus behavior could not be inspected. Vite emitted a sandbox WebSocket warning during SSR; render assertions still completed successfully.

## Security and runtime

No new endpoint or identity behavior. Existing ownership, CSRF, rate limits, interview answer validation and clinician-review gating remain in place. No real patient data or credentials were used in checks. Restart the existing `npm run dev` process to load backend quick replies; the frontend supports typed answers with the previous backend too.
