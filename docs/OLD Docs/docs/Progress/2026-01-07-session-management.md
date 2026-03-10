# Session Management Implementation

**Date:** 2026-01-07

## Overview

Implemented professional session management with a "New Chat" button, allowing users to start fresh conversations at any time.

## Problem

Previously, the session persisted for the entire browser tab lifetime using `sessionStorage`. There was no way for users to start a new conversation without closing the tab.

## Solution

Added a "New Chat" button (similar to ChatGPT) that:
1. Generates a fresh session ID
2. Clears all chat state
3. Returns user to the case selection screen

## Architecture

### Session Flow

```
User clicks "New Chat"
       │
       ▼
┌──────────────────────┐
│  generateSessionId() │  ← crypto.randomUUID()
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│  sessionStorage.set  │  ← Persist new ID
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│  Reset all state:    │
│  - messages = []     │
│  - selectedCase = null│
│  - questionnaire = null│
│  - UI state reset    │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│  Case Selector shown │
└──────────────────────┘
```

### Component Hierarchy

```
Chat.tsx
  └── useChat() hook
        └── startNewSession()
              │
              ▼
        SessionShell (onNewChat prop)
              │
              ▼
        ChatSidebar (onNewChat prop)
              │
              ▼
        "New Chat" button onClick
```

## Files Changed

| File | Change |
|------|--------|
| `frontend/src/features/chat/hooks/useChat.ts` | Added `startNewSession()` function |
| `frontend/src/pages/Chat.tsx` | Pass `startNewSession` to `SessionShell` |
| `frontend/src/layouts/SessionShell.tsx` | Added `onNewChat` prop, pass to sidebar |
| `frontend/src/features/chat/components/ChatSidebar.tsx` | Wire button to `onNewChat` |

## Session ID Generation

```typescript
function generateSessionId(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `session_${crypto.randomUUID()}`;
  }
  // Fallback for older browsers
  const timestamp = Date.now().toString(36);
  const randomPart = Math.random().toString(36).substring(2, 15);
  return `session_${timestamp}_${randomPart}`;
}
```

## startNewSession Implementation

```typescript
const startNewSession = useCallback(() => {
  // Generate new session ID
  const newSessionId = generateSessionId();

  // Update sessionStorage
  try {
    sessionStorage.setItem(STORAGE_KEY, newSessionId);
  } catch {
    // Ignore if sessionStorage is blocked (private browsing)
  }

  // Reset all state
  setSessionId(newSessionId);
  setMessages([]);
  setInput("");
  setStarted(false);
  setShowTitle(false);
  setHeroVisible(true);
  setQuestionnaire(null);
  setSelectedCase(null);
}, []);
```

## Professional Session Practices

| Approach | Description | Use Case |
|----------|-------------|----------|
| **New Chat button** | User-initiated fresh start | Chat apps (ChatGPT, Claude) |
| Time-based expiry (TTL) | Auto-expire after X minutes idle | General web apps |
| Server-side TTL | Backend invalidates old sessions | Enterprise apps |
| Sliding window | Expiry resets on activity | Banking, sensitive apps |

We chose the "New Chat" approach as it's:
- User-controlled (no surprise session loss)
- Simple to implement
- Industry standard for chat applications

## Future Considerations

1. **Session history**: Allow users to view/resume past sessions from sidebar
2. **Auto-expire option**: Add configurable inactivity timeout
3. **Backend cleanup**: Periodic cleanup of old sessions in database
4. **Session naming**: Let users name/rename their sessions

## Testing

1. Start a chat, send messages
2. Click "New Chat" button
3. Verify:
   - New session ID generated (check sessionStorage)
   - All messages cleared
   - Returns to case selector
   - Old session preserved in database (can be loaded from history)
