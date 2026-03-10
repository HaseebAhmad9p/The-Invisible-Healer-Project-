import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  [
    "inline-flex items-center rounded-[var(--radius-chip)] border px-2.5 py-0.5 text-xs font-semibold",
    "transition-colors focus:outline-none focus:ring-2 focus:ring-[hsl(var(--brand-focus))] focus:ring-offset-2 focus:ring-offset-[hsl(var(--bg-app))]",
  ].join(" "),
  {
    variants: {
      variant: {
        default:
          "border-transparent bg-[hsl(var(--brand-primary))] text-[hsl(var(--text-inverse))] hover:bg-[hsl(var(--brand-primary-hover))]",
        secondary:
          "border-transparent bg-[hsl(var(--surface-2))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-3))]",
        destructive:
          "border-transparent bg-[hsl(var(--status-error))] text-[hsl(var(--text-inverse))] hover:bg-[hsl(var(--status-error))]",
        success:
          "border-[hsl(var(--status-success) / 0.3)] bg-[hsl(var(--status-success-soft))] text-[hsl(var(--status-success))]",
        warning:
          "border-[hsl(var(--status-warning) / 0.3)] bg-[hsl(var(--status-warning-soft))] text-[hsl(var(--status-warning))]",
        error:
          "border-[hsl(var(--status-error) / 0.3)] bg-[hsl(var(--status-error-soft))] text-[hsl(var(--status-error))]",
        outline: "border-[hsl(var(--border-default))] text-[hsl(var(--text-primary))]",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
