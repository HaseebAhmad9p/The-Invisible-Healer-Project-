# Frontend Fixes - January 13, 2026

## Summary

Fixed all 5 ESLint errors in the frontend. Build and TypeScript checks pass successfully.

---

## Fixes Applied

### 1. MultiSelect.tsx - React Hooks Called Conditionally

**File:** `frontend/src/features/admin/components/MultiSelect.tsx`

**Problem:** `useState` and `useMemo` were called after an early return, violating React's rules of hooks.

**Before:**
```tsx
const MultiSelect = ({ options, selected, onChange, emptyLabel }) => {
  if (options.length === 0) {
    return <p>...</p>;  // Early return BEFORE hooks
  }

  const [open, setOpen] = useState(false);  // ❌ Hook after condition
  const selectedSet = useMemo(...);          // ❌ Hook after condition
  const selectedOptions = useMemo(...);      // ❌ Hook after condition
```

**After:**
```tsx
const MultiSelect = ({ options, selected, onChange, emptyLabel }) => {
  const [open, setOpen] = useState(false);   // ✅ Hook at top level
  const selectedSet = useMemo(...);          // ✅ Hook at top level
  const selectedOptions = useMemo(...);      // ✅ Hook at top level

  if (options.length === 0) {
    return <p>...</p>;  // Early return AFTER hooks
  }
```

---

### 2. command.tsx - Empty Interface

**File:** `frontend/src/shared/components/ui/command.tsx`

**Problem:** Empty interface extending supertype is redundant.

**Before:**
```tsx
interface CommandDialogProps extends DialogProps {}
```

**After:**
```tsx
type CommandDialogProps = DialogProps;
```

---

### 3. textarea.tsx - Empty Interface

**File:** `frontend/src/shared/components/ui/textarea.tsx`

**Problem:** Same as above - empty interface extending supertype.

**Before:**
```tsx
export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {}
```

**After:**
```tsx
export type TextareaProps = React.TextareaHTMLAttributes<HTMLTextAreaElement>;
```

---

### 4. Chat.tsx - Missing useEffect Dependency

**File:** `frontend/src/pages/Chat.tsx`

**Problem:** `inputRef` was used inside useEffect but not listed in dependency array.

**Before:**
```tsx
useEffect(() => {
  inputRef.current?.focus();
}, []);  // ❌ Missing inputRef
```

**After:**
```tsx
useEffect(() => {
  inputRef.current?.focus();
}, [inputRef]);  // ✅ inputRef included
```

---

### 5. httpClient.ts - Unused ESLint Disable

**File:** `frontend/src/api/httpClient.ts`

**Problem:** Unnecessary eslint-disable comment (the rule it disabled wasn't triggering).

**Before:**
```tsx
// eslint-disable-next-line @typescript-eslint/no-unsafe-return
return (await response.json()) as T;
```

**After:**
```tsx
return (await response.json()) as T;
```

---

## Results

| Check | Before | After |
|-------|--------|-------|
| ESLint Errors | 5 | 0 |
| ESLint Warnings | 13 | 11 |
| TypeScript | Pass | Pass |
| Build | Pass | Pass |

**Remaining warnings:** All 11 are low-priority `react-refresh/only-export-components` warnings in shadcn UI components. These only affect hot reload during development and don't impact production.
