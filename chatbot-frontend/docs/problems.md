# Pillar 1: Frontend Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.1

---

## What's Good

- Modern stack (React 18, TypeScript, Vite)
- Component architecture is clean
- shadcn/ui for consistent design
- React Query ready (though underutilized)

---

## Problem 1: No Error Boundaries

### Current State

```tsx
// If ChatWindow crashes, entire app crashes
function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/chat" element={<Chat />} /> {/* Crash = white screen */}
      </Routes>
    </BrowserRouter>
  );
}
```

### Why This Happens

React's default behavior is to unmount the entire tree on unhandled errors. Without error boundaries, one bug in a child component kills your whole app.

### Production Fix

```tsx
// Create ErrorBoundary.tsx
class ErrorBoundary extends React.Component<
  { children: React.ReactNode; fallback?: React.ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    // Send to Sentry/LogRocket
    console.error('UI Error:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || <ErrorFallback />;
    }
    return this.props.children;
  }
}

// Usage
function App() {
  return (
    <ErrorBoundary fallback={<ErrorPage />}>
      <BrowserRouter>
        <Routes>...</Routes>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
```

---

## Problem 2: Session ID Management

### Current State

```typescript
// CURRENT in useChat.ts
const getSessionId = (): string => {
  let id = sessionStorage.getItem('tih_session_id');
  if (!id) {
    id = crypto.randomUUID?.() || `session_${Date.now()}`;
    sessionStorage.setItem('tih_session_id', id);
  }
  return id;
};
```

### What's Wrong

- `sessionStorage` = lost when tab closes
- User refreshes chat -> loses entire conversation
- User opens new tab -> different session (confusing)

### Better Approach

```typescript
// Use localStorage for persistence across tabs/sessions
const getSessionId = (): string => {
  // Check URL first (for shareable links)
  const urlParams = new URLSearchParams(window.location.search);
  const urlSession = urlParams.get('session');
  if (urlSession) return urlSession;

  // Then check localStorage
  let id = localStorage.getItem('tih_session_id');
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem('tih_session_id', id);
  }
  return id;
};

// For new chat, explicitly clear
const startNewSession = () => {
  const newId = crypto.randomUUID();
  localStorage.setItem('tih_session_id', newId);
  return newId;
};
```

---

## Decision Matrix

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| **Current (sessionStorage)** | Simple | Data lost on close | Bad for UX |
| **localStorage** | Persists | Shared across tabs | Good default |
| **URL-based sessions** | Shareable | Complex | Good for support |
| **Backend-managed** | Most robust | Requires auth | Best long-term |

**Recommendation:** Use localStorage now, migrate to backend-managed when you add auth.

---

## Action Items

| Task | Effort | Priority |
|------|--------|----------|
| Add Error Boundaries | 1 day | MEDIUM |
| Switch to localStorage | 2 hours | MEDIUM |
| Fix ESLint errors (see frontend-problems.md) | 1-2 hours | HIGH |
