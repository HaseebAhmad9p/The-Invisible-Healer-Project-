# Frontend Documentation

The Invisible Healer has two separate frontend applications:

1. **Chatbot Frontend** - User-facing health assessment chatbot
2. **Admin Frontend** - Content management system

Both share similar technology stacks but serve different purposes.

## Technology Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.3 | UI framework |
| TypeScript | 5.8 | Type safety |
| Vite | 5.4 | Build tool |
| TailwindCSS | 3.4 | Styling |
| shadcn/ui | Latest | Component library |
| React Router | 6.30 | Routing |
| React Query | 5.83 | Data fetching (Admin) |
| React Hook Form | 7.61 | Form handling |
| Zod | 3.25 | Schema validation |
| Lucide React | 0.462 | Icons |

---

## Admin Frontend

Located in `/admin-frontend/`

### Project Structure

```
admin-frontend/
├── src/
│   ├── app/
│   │   └── routes.tsx           # Route definitions
│   │
│   ├── features/
│   │   ├── admin/
│   │   │   ├── api/
│   │   │   │   ├── adminApi.ts  # API methods
│   │   │   │   └── adminClient.ts # HTTP client
│   │   │   ├── pages/
│   │   │   │   ├── HealthIssuesPage.tsx
│   │   │   │   ├── SymptomsPage.tsx
│   │   │   │   ├── CategoriesPage.tsx
│   │   │   │   ├── RedFlagsPage.tsx
│   │   │   │   ├── RemediesPage.tsx
│   │   │   │   ├── ProductsPage.tsx
│   │   │   │   ├── FoodsPage.tsx
│   │   │   │   ├── FoodCategoriesPage.tsx
│   │   │   │   ├── BlogPostsPage.tsx
│   │   │   │   ├── VideosPage.tsx
│   │   │   │   ├── DoctorsPage.tsx
│   │   │   │   └── ConsultationsPage.tsx
│   │   │   ├── types.ts         # TypeScript interfaces
│   │   │   └── utils/
│   │   │       └── idGenerator.ts
│   │   │
│   │   └── auth/
│   │       ├── components/
│   │       │   └── ProtectedRoute.tsx
│   │       └── pages/
│   │           └── LoginPage.tsx
│   │
│   ├── layouts/
│   │   ├── AdminLayout.tsx      # Main layout wrapper
│   │   └── AdminSidebar.tsx     # Navigation sidebar
│   │
│   ├── pages/
│   │   ├── Dashboard.tsx        # Home dashboard
│   │   ├── NotFound.tsx         # 404 page
│   │   └── PlaceholderPage.tsx  # Placeholder for WIP pages
│   │
│   ├── shared/
│   │   └── components/
│   │       └── ui/              # shadcn/ui components
│   │           ├── button.tsx
│   │           ├── card.tsx
│   │           ├── dialog.tsx
│   │           ├── input.tsx
│   │           ├── select.tsx
│   │           ├── table.tsx
│   │           └── ...
│   │
│   ├── lib/
│   │   └── utils.ts             # Utility functions (cn)
│   │
│   ├── App.tsx                  # Root component
│   └── main.tsx                 # Entry point
│
├── public/                      # Static assets
├── index.html                   # HTML template
├── vite.config.ts              # Vite configuration
├── tailwind.config.js          # Tailwind configuration
└── tsconfig.json               # TypeScript configuration
```

### Routing

Routes are defined in `src/app/routes.tsx`:

| Path | Component | Description |
|------|-----------|-------------|
| `/login` | LoginPage | Authentication |
| `/dashboard` | Dashboard | Home page |
| `/health-issues` | HealthIssuesPage | Manage conditions |
| `/symptoms` | SymptomsPage | Manage symptoms |
| `/categories` | CategoriesPage | Manage categories |
| `/red-flags` | RedFlagsPage | Manage red flags |
| `/remedies` | RemediesPage | Manage remedies |
| `/products` | ProductsPage | Manage products |
| `/foods` | FoodsPage | Manage foods |
| `/food-categories` | FoodCategoriesPage | Manage food categories |
| `/blog-posts` | BlogPostsPage | Manage articles |
| `/videos` | VideosPage | Manage videos |
| `/doctors` | DoctorsPage | Manage doctors |
| `/consultations` | ConsultationsPage | Manage requests |

### API Client

The API client is configured in `src/features/admin/api/adminClient.ts`:

```typescript
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const adminClient = {
  get: async <T>(path: string): Promise<T> => {
    const response = await fetch(`${API_URL}${path}`);
    if (!response.ok) throw new Error("Request failed");
    return response.json();
  },

  post: async <T>(path: string, data: unknown): Promise<T> => {
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error("Request failed");
    return response.json();
  },

  // put, patch, delete methods...
};
```

### API Methods

All API methods are in `src/features/admin/api/adminApi.ts`:

```typescript
export const adminApi = {
  // Health Issues
  listHealthIssues: () => adminClient.get<HealthIssue[]>("/admin/health-issues"),
  getHealthIssue: (id: string) => adminClient.get<HealthIssue>(`/admin/health-issues/${id}`),
  createHealthIssue: (payload: HealthIssuePayload) =>
    adminClient.post<HealthIssue>("/admin/health-issues", payload),
  updateHealthIssue: (id: string, payload: HealthIssuePayload) =>
    adminClient.put<HealthIssue>(`/admin/health-issues/${id}`, payload),
  deleteHealthIssue: (id: string) =>
    adminClient.delete<void>(`/admin/health-issues/${id}`),

  // Similar patterns for all entities...

  // File uploads use FormData
  uploadFoodImage: async (file: File, foodId?: string) => {
    const formData = new FormData();
    formData.append("file", file);
    if (foodId) formData.append("food_id", foodId);

    const response = await fetch(`${API_URL}/admin/uploads/food-image`, {
      method: "POST",
      body: formData,
    });
    return response.json();
  },
};
```

### TypeScript Types

Types mirror the backend Pydantic models in `src/features/admin/types.ts`:

```typescript
// Metadata for most entities
export interface Metadata {
  version: number;
  last_updated: string;
}

// Health Issue
export interface HealthIssue {
  id: string;
  name: string;
  category_id: string;
  overview: string;
  aliases: string[];
  severity_class: SeverityClass;
  red_flag_ids: string[];
  baseline_product_ids: string[];
  baseline_remedy_ids: string[];
  status: HealthIssueStatus;
  metadata: Metadata;
}

export interface HealthIssuePayload {
  id?: string;
  name: string;
  category_id: string;
  overview: string;
  aliases?: string[];
  severity_class?: SeverityClass;
  red_flag_ids?: string[];
  baseline_product_ids?: string[];
  baseline_remedy_ids?: string[];
  status?: HealthIssueStatus;
}

// Timestamp entities (no Metadata)
export interface Doctor {
  id: string;
  full_name: string;
  display_name?: string;
  photo_url?: string;
  // ... other fields
  created_at?: string;
  updated_at?: string;
}
```

### Page Component Pattern

Admin pages follow a consistent pattern:

```typescript
import { useState, useEffect } from "react";
import { adminApi } from "../api/adminApi";
import type { HealthIssue, HealthIssuePayload } from "../types";

export default function HealthIssuesPage() {
  // State
  const [items, setItems] = useState<HealthIssue[]>([]);
  const [loading, setLoading] = useState(true);
  const [editItem, setEditItem] = useState<HealthIssue | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  // Load data
  useEffect(() => {
    loadItems();
  }, []);

  const loadItems = async () => {
    setLoading(true);
    try {
      const data = await adminApi.listHealthIssues();
      setItems(data);
    } catch (error) {
      console.error("Failed to load:", error);
    } finally {
      setLoading(false);
    }
  };

  // CRUD handlers
  const handleCreate = async (payload: HealthIssuePayload) => {
    await adminApi.createHealthIssue(payload);
    loadItems();
    setDialogOpen(false);
  };

  const handleUpdate = async (id: string, payload: HealthIssuePayload) => {
    await adminApi.updateHealthIssue(id, payload);
    loadItems();
    setDialogOpen(false);
  };

  const handleDelete = async (id: string) => {
    if (confirm("Are you sure?")) {
      await adminApi.deleteHealthIssue(id);
      loadItems();
    }
  };

  // Render
  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Health Issues</h1>
        <Button onClick={() => { setEditItem(null); setDialogOpen(true); }}>
          Add New
        </Button>
      </div>

      {loading ? (
        <div>Loading...</div>
      ) : (
        <Table>
          {/* Table content */}
        </Table>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        {/* Form dialog */}
      </Dialog>
    </div>
  );
}
```

### Sidebar Navigation

The sidebar in `src/layouts/AdminSidebar.tsx` organizes navigation:

```typescript
const navigation: NavGroup[] = [
  {
    title: "Project Overview",
    items: [
      { title: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
    ],
  },
  {
    title: "Content Management",
    items: [
      { title: "Health Issues", href: "/health-issues", icon: Heart },
      { title: "Symptoms", href: "/symptoms", icon: Stethoscope },
      { title: "Categories", href: "/categories", icon: FolderTree },
      { title: "Red Flags", href: "/red-flags", icon: AlertTriangle },
      { title: "Remedies", href: "/remedies", icon: Pill },
      { title: "Products", href: "/products", icon: Package },
      {
        title: "Foods",
        icon: Apple,
        children: [
          { title: "Foods", href: "/foods" },
          { title: "Food Categories", href: "/food-categories" },
        ],
      },
    ],
  },
  {
    title: "Content & Media",
    items: [
      { title: "Blog Posts", href: "/blog-posts", icon: FileText },
      { title: "Videos", href: "/videos", icon: Video },
    ],
  },
  {
    title: "Professionals",
    items: [
      { title: "Doctors", href: "/doctors", icon: UserCheck },
      { title: "Consultations", href: "/consultations", icon: CalendarClock },
    ],
  },
];
```

### Protected Routes

Authentication is handled by `ProtectedRoute` component:

```typescript
export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <LoadingSpinner />;
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
}
```

---

## Chatbot Frontend

Located in `/chatbot-frontend/`

### Project Structure

```
chatbot-frontend/
├── src/
│   ├── components/
│   │   ├── Chat/
│   │   │   ├── ChatContainer.tsx
│   │   │   ├── ChatMessage.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   └── QuestionOptions.tsx
│   │   └── ui/                  # shadcn/ui components
│   │
│   ├── services/
│   │   └── chatApi.ts           # Chat API client
│   │
│   ├── hooks/
│   │   └── useChat.ts           # Chat state hook
│   │
│   ├── App.tsx
│   └── main.tsx
│
├── public/
├── index.html
├── vite.config.ts
└── tailwind.config.js
```

### Chat Flow

1. User enters symptoms/message
2. Frontend sends to `/api/v1/chat/message`
3. Backend returns response with:
   - Message text
   - Current phase
   - Question (if asking)
   - Options (if applicable)
4. Frontend renders appropriate UI

### Chat API Service

```typescript
// services/chatApi.ts
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface ChatRequest {
  session_id: string;
  message: string;
  case?: number;
}

export interface ChatResponse {
  response: {
    message: string;
    phase: string;
    symptom?: {
      id: string;
      name: string;
    };
    question?: {
      id: string;
      text: string;
      type: string;
      options?: string[];
    };
  };
}

export const chatApi = {
  sendMessage: async (request: ChatRequest): Promise<ChatResponse> => {
    const response = await fetch(`${API_URL}/api/v1/chat/message`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
    return response.json();
  },

  getHistory: async (sessionId: string) => {
    const response = await fetch(`${API_URL}/api/v1/chat/history/${sessionId}`);
    return response.json();
  },
};
```

### Chat Hook

```typescript
// hooks/useChat.ts
import { useState, useCallback } from "react";
import { chatApi, ChatResponse } from "../services/chatApi";

export function useChat() {
  const [sessionId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);

  const sendMessage = useCallback(async (text: string) => {
    setLoading(true);

    // Add user message
    setMessages(prev => [...prev, { role: "user", content: text }]);

    try {
      const response = await chatApi.sendMessage({
        session_id: sessionId,
        message: text,
      });

      // Add assistant message
      setMessages(prev => [...prev, {
        role: "assistant",
        content: response.response.message
      }]);

      // Set current question if present
      if (response.response.question) {
        setCurrentQuestion(response.response.question);
      } else {
        setCurrentQuestion(null);
      }
    } catch (error) {
      console.error("Chat error:", error);
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  return { messages, loading, currentQuestion, sendMessage };
}
```

---

## Styling

Both frontends use TailwindCSS with shadcn/ui components.

### Tailwind Configuration

```javascript
// tailwind.config.js
module.exports = {
  darkMode: ["class"],
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        border: "hsl(var(--border))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        // ... more colors
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
```

### CSS Variables

```css
/* index.css */
@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 222.2 84% 4.9%;
    --primary: 222.2 47.4% 11.2%;
    --primary-foreground: 210 40% 98%;
    /* ... */
  }

  .dark {
    --background: 222.2 84% 4.9%;
    --foreground: 210 40% 98%;
    /* ... */
  }
}
```

### Using cn() Utility

```typescript
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// Usage
<div className={cn(
  "p-4 rounded-lg",
  isActive && "bg-primary text-primary-foreground",
  className
)} />
```

---

## Environment Variables

### Admin Frontend (.env.local)

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

### Chatbot Frontend (.env.local)

```env
VITE_API_URL=http://localhost:8000
```

---

## Build & Development

### Development

```bash
# Admin Frontend
cd admin-frontend
npm install
npm run dev  # http://localhost:5174

# Chatbot Frontend
cd chatbot-frontend
npm install
npm run dev  # http://localhost:5173
```

### Production Build

```bash
npm run build
npm run preview  # Preview production build
```

### Linting

```bash
npm run lint
```

---

## Component Library (shadcn/ui)

Components are in `src/shared/components/ui/` (admin) or `src/components/ui/` (chatbot).

### Adding Components

```bash
npx shadcn-ui@latest add button
npx shadcn-ui@latest add dialog
npx shadcn-ui@latest add table
```

### Key Components Used

| Component | Purpose |
|-----------|---------|
| Button | Actions |
| Card | Content containers |
| Dialog | Modals |
| Table | Data display |
| Input | Text input |
| Select | Dropdowns |
| Textarea | Multi-line input |
| Badge | Status indicators |
| Toast | Notifications |
| Tabs | Tab navigation |
| Accordion | Collapsible sections |
