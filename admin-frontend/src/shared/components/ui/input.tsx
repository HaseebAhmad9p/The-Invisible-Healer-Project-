import * as React from "react";

import { cn } from "@/lib/utils";

const Input = React.forwardRef<HTMLInputElement, React.ComponentProps<"input">>(
  ({ className, type, ...props }, ref) => {
    return (
      <input
        type={type}
        className={cn(
          "flex h-11 w-full rounded-[var(--radius-base)] border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] px-4 py-3 text-sm text-[hsl(var(--text-primary))] ring-offset-[hsl(var(--bg-app))]",
          "file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-foreground",
          "placeholder:text-[hsl(var(--text-muted))] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] focus-visible:ring-offset-2",
          "disabled:cursor-not-allowed disabled:opacity-50",
          className,
          "aria-[invalid=true]:border-[hsl(var(--danger))] aria-[invalid=true]:focus-visible:ring-[hsl(var(--danger))]",
        )}
        ref={ref}
        {...props}
      />
    );
  },
);
Input.displayName = "Input";

export { Input };
