import type { ReactNode } from "react";
import { AdminLayout } from "@/layouts/AdminLayout";
import { PageHeader } from "@/shared/components/PageHeader";

type AdminShellProps = {
  children: ReactNode;
  title?: string;
  description?: string;
  actions?: ReactNode;
};

const AdminShell = ({ children, title, description, actions }: AdminShellProps) => {
  return (
    <AdminLayout>
      <div className="space-y-6">
        {title && (
          <PageHeader title={title} description={description} actions={actions} />
        )}
        {children}
      </div>
    </AdminLayout>
  );
};

export default AdminShell;
