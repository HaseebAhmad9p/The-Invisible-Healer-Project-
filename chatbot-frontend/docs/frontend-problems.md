# Frontend Problems

**Date:** January 13, 2026

## Build Status

- **Vite Build:** ✅ Passes (chunk size warning only)
- **TypeScript:** ✅ No type errors
- **ESLint:** ❌ 5 errors, 13 warnings

---

## Errors (Must Fix)

### 1. React Hooks Called Conditionally

**File:** `frontend/src/features/admin/components/MultiSelect.tsx`
**Lines:** 26-28

```
error  React Hook "useState" is called conditionally
error  React Hook "useMemo" is called conditionally (x2)
```

**Why It's Bad:**
- React Hooks must be called in the exact same order every render
- Calling hooks inside conditions causes unpredictable behavior and crashes
- This is a fundamental React rule violation

**Fix:**
Move all hooks to the top level of the component, before any conditions or early returns.

---

### 2. Empty Interface Extends Supertype

**File:** `frontend/src/shared/components/ui/command.tsx`
**Line:** 24

```
error  An interface declaring no members is equivalent to its supertype
```

**Fix:**
```typescript
// Instead of:
interface CommandDialogProps extends DialogProps {}

// Use:
type CommandDialogProps = DialogProps;
```

---

### 3. Empty Interface Extends Supertype

**File:** `frontend/src/shared/components/ui/textarea.tsx`
**Line:** 5

```
error  An interface declaring no members is equivalent to its supertype
```

**Fix:**
Same as above - use `type` alias instead of empty `interface`.

---

## Warnings (Lower Priority)

### 1. Fast Refresh Export Warnings (10 occurrences)

**Files:**
- `ColorThemeProvider.tsx:45`
- `routes.tsx:39`
- `Button.tsx:1`
- `badge.tsx:41`
- `button.tsx:59`
- `form.tsx:129`
- `navigation-menu.tsx:111`
- `sidebar.tsx:636`
- `sonner.tsx:27`
- `toggle.tsx:37`
- `ThemeProvider.tsx:14`

**Issue:**
Fast refresh only works when a file exports only components. Exporting constants, functions, or contexts alongside components breaks hot reload.

**Fix:**
Move non-component exports (constants, contexts, utility functions) to separate files.

---

### 2. Missing useEffect Dependency

**File:** `frontend/src/pages/Chat.tsx`
**Line:** 33

```
warning  React Hook useEffect has a missing dependency: 'inputRef'
```

**Fix:**
Add `inputRef` to the dependency array or use a ref callback pattern.

---

### 3. Unused ESLint Disable Directive

**File:** `frontend/src/api/httpClient.ts`
**Line:** 33

```
warning  Unused eslint-disable directive
```

**Fix:**
Remove the unnecessary `// eslint-disable-next-line @typescript-eslint/no-unsafe-return` comment.

---

## Summary

| Severity | Count | Action |
|----------|-------|--------|
| Errors | 5 | Fix immediately |
| Warnings | 13 | Fix when convenient |

### Priority Order

1. **MultiSelect.tsx** - React hooks bug (can cause crashes)
2. **command.tsx** / **textarea.tsx** - Empty interface (quick fix)
3. **Chat.tsx** - Missing dependency (potential stale closure)
4. **Fast refresh warnings** - Dev experience only (low priority)
