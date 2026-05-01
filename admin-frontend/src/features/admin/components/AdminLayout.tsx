import type { ReactNode } from "react";
import AdminShell from "@/layouts/AdminShell";

const AdminLayout = ({ children }: { children: ReactNode }) => {
  return <AdminShell>{children}</AdminShell>;
};

export default AdminLayout;
