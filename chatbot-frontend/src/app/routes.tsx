import { useRoutes, type RouteObject } from "react-router-dom";
import type { ReactNode } from "react";
import Landing from "@/pages/Landing";
import ChatEntry from "@/pages/ChatEntry";
import Login from "@/pages/Login";
import Signup from "@/pages/Signup";
import ForgotPassword from "@/pages/ForgotPassword";
import ResetPassword from "@/pages/ResetPassword";
import VerifyEmail from "@/pages/VerifyEmail";
import HealthIssues from "@/pages/HealthIssues";
import HealthIssueDetail from "@/pages/HealthIssueDetail";
import Symptoms from "@/pages/Symptoms";
import SymptomDetail from "@/pages/SymptomDetail";
import Remedies from "@/pages/Remedies";
import RemedyDetail from "@/pages/RemedyDetail";
import Products from "@/pages/Products";
import ProductDetail from "@/pages/ProductDetail";
import Categories from "@/pages/Categories";
import CategoryDetail from "@/pages/CategoryDetail";
import Foods from "@/pages/Foods";
import FoodDetail from "@/pages/FoodDetail";
import Doctors from "@/pages/Doctors";
import DoctorDetail from "@/pages/DoctorDetail";
import Blogs from "@/pages/Blogs";
import BlogDetail from "@/pages/BlogDetail";
import Settings from "@/pages/Settings";
import NotFound from "@/pages/NotFound";
import { ProtectedRoute } from "@/features/auth/components/ProtectedRoute";

// Chatbot-only routes - Admin is on a separate deployment

const protect = (element: ReactNode) => <ProtectedRoute>{element}</ProtectedRoute>;

const publicRoutes: RouteObject[] = [
  { path: "/", element: <Landing /> },
  { path: "/chat", element: <ChatEntry /> },
  { path: "/login", element: <Login /> },
  { path: "/signup", element: <Signup /> },
  { path: "/forgot-password", element: <ForgotPassword /> },
  { path: "/reset-password", element: <ResetPassword /> },
  { path: "/verify-email", element: <VerifyEmail /> },
  { path: "*", element: <NotFound /> },
];

const sessionRoutes: RouteObject[] = [
  { path: "/health-issues", element: protect(<HealthIssues />) },
  { path: "/health-issues/:id", element: protect(<HealthIssueDetail />) },
  { path: "/symptoms", element: protect(<Symptoms />) },
  { path: "/symptoms/:id", element: protect(<SymptomDetail />) },
  { path: "/remedies", element: protect(<Remedies />) },
  { path: "/remedies/:id", element: protect(<RemedyDetail />) },
  { path: "/products", element: protect(<Products />) },
  { path: "/products/:id", element: protect(<ProductDetail />) },
  { path: "/categories", element: protect(<Categories />) },
  { path: "/categories/:id", element: protect(<CategoryDetail />) },
  { path: "/foods", element: protect(<Foods />) },
  { path: "/foods/:id", element: protect(<FoodDetail />) },
  { path: "/doctors", element: protect(<Doctors />) },
  { path: "/doctors/:id", element: protect(<DoctorDetail />) },
  { path: "/blogs", element: protect(<Blogs />) },
  { path: "/blogs/:id", element: protect(<BlogDetail />) },
  { path: "/settings", element: protect(<Settings />) },
];

export const routes: RouteObject[] = [...publicRoutes, ...sessionRoutes];

export const AppRoutes = () => useRoutes(routes);
