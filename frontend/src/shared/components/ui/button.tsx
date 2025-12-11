import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  [
    "inline-flex items-center justify-center whitespace-nowrap rounded-[12px] text-sm font-medium",
    "gap-2 px-5 h-11",
    "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2",
    "disabled:opacity-60 disabled:pointer-events-none",
    "shadow-[0_0_0_rgba(0,0,0,0)]",
    "[&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0",
    "active:translate-y-[1px]",
  ].join(" "),
  {
    variants: {
      variant: {
        default: "bg-[hsl(var(--accent-200))] text-white hover:bg-[hsl(var(--accent-100))] active:bg-[hsl(var(--accent-300))] shadow-[0_0_20px_var(--accent-glow)]",
        destructive: "bg-[hsl(var(--danger))] text-white hover:bg-[hsl(var(--danger))] active:bg-[hsl(var(--danger))] shadow-[var(--shadow-medium)]",
        outline: "border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-600))] shadow-[var(--shadow-medium)]",
        secondary: "bg-[hsl(var(--surface-600))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-500))] shadow-[var(--shadow-medium)]",
        ghost: "text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-600))] shadow-[var(--shadow-medium)]",
        link: "text-primary underline-offset-4 hover:underline",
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
