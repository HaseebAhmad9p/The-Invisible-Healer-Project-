import type { ReactNode } from "react";
import ChatSidebar from "@/features/chat/components/ChatSidebar";
import { useChatHistory } from "@/features/history/hooks/useChatHistory";

type AdminShellProps = {
  children: ReactNode;
  title?: ReactNode;
  actions?: ReactNode;
};

const AdminShell = ({ children, title, actions }: AdminShellProps) => {
  const { history } = useChatHistory();

  return (
    <div className="admin-shell h-screen w-screen overflow-hidden bg-background">
      <div className="flex h-full">
        <div className="w-[300px] h-full">
          <ChatSidebar entries={history} />
        </div>

        <div className="flex-1 h-full overflow-hidden">
          <main className="h-full overflow-y-auto">
            <div className="max-w-[1100px] w-full mx-auto px-6 py-10 space-y-8">
              {(title || actions) && (
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  {title}
                  {actions}
                </div>
              )}
              {children}
            </div>
          </main>
        </div>
      </div>
    </div>
  );
};

export default AdminShell;
