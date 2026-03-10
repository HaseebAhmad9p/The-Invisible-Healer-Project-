# Follow-Up Question System - Second Pass (UI + Admin)

## Scope Delivered
This pass implements the previously deferred next tasks:
- structured follow-up suggestions in backend chat response contract
- chatbot UI dynamic follow-up suggestion chips (click-to-send)
- admin runtime follow-up policy management
- runtime policy DB persistence and dynamic backend usage

## Implementation Style
- backward-compatible response extension (`followup_suggestions` optional)
- runtime fallback-safe config loading (defaults if DB unavailable)
- UI changes scoped to latest assistant message suggestions
