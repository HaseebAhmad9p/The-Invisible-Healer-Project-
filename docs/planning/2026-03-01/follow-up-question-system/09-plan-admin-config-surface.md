# GSD Plan 09 - Admin Follow-Up Configuration (Next Pass)

## Objective
Expose follow-up policy controls from admin/runtime config without code edits.

## Tasks
1. Add admin-configurable values for depth limit and answer length limits.
2. Add toggles for fallback strategy and repeat handling mode.
3. Validate secure defaults and guard invalid config values.

## Success Criteria
- Config values editable from admin and applied safely.
- Invalid config does not break chat flow.
- Defaults remain medically conservative.
