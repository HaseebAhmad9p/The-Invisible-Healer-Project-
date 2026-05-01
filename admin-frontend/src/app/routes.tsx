import { useRoutes, Navigate, type RouteObject } from "react-router-dom";
import Dashboard from "@/pages/Dashboard";
import NotFound from "@/pages/NotFound";
import PlaceholderPage from "@/pages/PlaceholderPage";
import HealthIssuesPage from "@/features/admin/pages/HealthIssuesPage";
import SymptomsPage from "@/features/admin/pages/SymptomsPage";
import CategoriesPage from "@/features/admin/pages/CategoriesPage";
import RedFlagsPage from "@/features/admin/pages/RedFlagsPage";
import RemediesPage from "@/features/admin/pages/RemediesPage";
import ProductsPage from "@/features/admin/pages/ProductsPage";
import FoodsPage from "@/features/admin/pages/FoodsPage";
import FoodCategoriesPage from "@/features/admin/pages/FoodCategoriesPage";
import BlogPostsPage from "@/features/admin/pages/BlogPostsPage";
import BlogPostMetadataPage from "@/features/admin/pages/BlogPostMetadataPage";
import BlogPostEditorPage from "@/features/admin/pages/BlogPostEditorPage";
import EntityContentEditorPage from "@/features/admin/pages/EntityContentEditorPage";
import VideosPage from "@/features/admin/pages/VideosPage";
import DoctorsPage from "@/features/admin/pages/DoctorsPage";
import ConsultationsPage from "@/features/admin/pages/ConsultationsPage";
import SettingsPage from "@/features/admin/pages/SettingsPage";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { ProtectedRoute } from "@/features/auth/components/ProtectedRoute";

// Admin Panel Routes - Deployed separately from chatbot
// Access: admin.theinvisiblehealer.com

// Helper to wrap routes with ProtectedRoute
const protect = (element: React.ReactNode) => (
  <ProtectedRoute>{element}</ProtectedRoute>
);

const adminRoutes: RouteObject[] = [
  // Public route - Login page
  { path: "/login", element: <LoginPage /> },

  // Redirect root to dashboard
  { path: "/", element: <Navigate to="/dashboard" replace /> },

  // Protected routes - require authentication
  { path: "/dashboard", element: protect(<Dashboard />) },

  // Content Management
  { path: "/health-issues", element: protect(<HealthIssuesPage />) },
  { path: "/content/:entityType/:id", element: protect(<EntityContentEditorPage />) },
  { path: "/symptoms", element: protect(<SymptomsPage />) },
  { path: "/categories", element: protect(<CategoriesPage />) },
  { path: "/red-flags", element: protect(<RedFlagsPage />) },
  { path: "/remedies", element: protect(<RemediesPage />) },
  { path: "/products", element: protect(<ProductsPage />) },
  { path: "/foods", element: protect(<FoodsPage />) },
  { path: "/food-categories", element: protect(<FoodCategoriesPage />) },

  // Content & Media
  { path: "/blog-posts", element: protect(<BlogPostsPage />) },
  { path: "/blog-posts/new", element: protect(<BlogPostMetadataPage />) },
  { path: "/blog-posts/:id/editor", element: protect(<BlogPostEditorPage />) },
  { path: "/blog-posts/:id", element: protect(<BlogPostMetadataPage />) },
  { path: "/videos", element: protect(<VideosPage />) },

  // Professionals
  { path: "/doctors", element: protect(<DoctorsPage />) },
  { path: "/consultations", element: protect(<ConsultationsPage />) },

  // Authentication / Users (placeholder)
  { path: "/users", element: protect(<PlaceholderPage title="Users" description="Manage admin users and permissions." />) },
  { path: "/roles", element: protect(<PlaceholderPage title="Roles & Policies" description="Configure role-based access control." />) },

  // System
  { path: "/settings", element: protect(<SettingsPage />) },

  // 404 page
  { path: "*", element: <NotFound /> },
];

export const routes: RouteObject[] = adminRoutes;

export const AppRoutes = () => useRoutes(routes);
