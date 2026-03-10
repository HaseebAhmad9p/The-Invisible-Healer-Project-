# Slash Picker (Chat Input)

## Purpose

The slash picker allows users to type "/" in the chat input and quickly select a health issue, similar to command pickers in chat apps. It improves discovery and speeds up Case 1 flows.

## What We Implemented

- Slash trigger detection anywhere in the input.
- Suggestions list from the health issue API.
- Keyboard navigation and selection.
- Auto-send on selection.
- Local cache for suggestion queries.

## How It Works

Trigger logic:
- The last "/" in the input is used.
- If whitespace exists after the slash, the picker hides.
- Only active in Case 1.

Selection:
- Up and down arrow keys move the active item.
- Enter selects the active item.
- Mouse click selects an item.
- On selection, the message is sent and the input clears.

Flow diagram:

```
User types "/mig"
 -> InputBar detects slash
 -> Fetch suggestions
 -> Render list
 -> User selects
 -> Auto-send
```

## Why It Exists

- Users expect fast, command-like selection in chat UX.
- Reduces typing and error-prone spelling.
- Aligns with modern chat patterns (Discord-like).

## Key Files

- `chatbot-frontend/src/features/chat/components/InputBar.tsx`
- `chatbot-frontend/src/features/chat/api/healthIssueApi.ts`
- `backend/app/api/v1/health_issues.py`
