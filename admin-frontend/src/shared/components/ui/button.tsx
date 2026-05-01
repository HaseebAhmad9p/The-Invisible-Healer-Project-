import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  [
    "inline-flex items-center justify-center whitespace-nowrap rounded-[var(--radius-base)] text-sm font-medium",
    "gap-2 px-5 h-11",
    "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] focus-visible:ring-offset-2 focus-visible:ring-offset-[hsl(var(--bg-app))]",
    "disabled:opacity-60 disabled:pointer-events-none",
    "shadow-none",
    "[&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0",
    "active:translate-y-[1px]",
  ].join(" "),
  {
    variants: {
      variant: {
        default:
          "bg-[hsl(var(--brand-primary))] text-[hsl(var(--text-inverse))] hover:bg-[hsl(var(--brand-primary-hover))] active:bg-[hsl(var(--brand-primary-active))] shadow-[var(--shadow-brand)]",
        destructive:
          "bg-[hsl(var(--status-error))] text-[hsl(var(--text-inverse))] hover:bg-[hsl(var(--status-error))] active:bg-[hsl(var(--status-error))] shadow-[var(--shadow-base)]",
        outline:
          "border border-[hsl(var(--border-default))] bg-[hsl(var(--surface))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-2))] shadow-[var(--shadow-base)]",
        secondary:
          "bg-[hsl(var(--surface-2))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-3))] shadow-[var(--shadow-base)]",
        ghost: "text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-2))] shadow-[var(--shadow-base)]",
        link: "text-[hsl(var(--brand-primary))] underline-offset-4 hover:underline",
      },
      size: {
        default: "h-11 px-5",
        sm: "h-10 px-4",
        lg: "h-12 px-6",
        icon: "h-11 w-11",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return <Comp className={cn(buttonVariants({ variant, size, className }))} ref={ref} {...props} />;
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
