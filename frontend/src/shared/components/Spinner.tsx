import { cn } from "@/lib/utils";

type SpinnerProps = {
  className?: string;
  size?: "sm" | "md" | "lg";
};

const sizeMap: Record<NonNullable<SpinnerProps["size"]>, string> = {
  sm: "h-4 w-4 border-2",
  md: "h-5 w-5 border-2",
  lg: "h-6 w-6 border-2",
};

const Spinner = ({ className, size = "md" }: SpinnerProps) => (
  <span
    className={cn(
      "inline-block animate-spin rounded-full border-muted-foreground/30 border-t-accent",
      sizeMap[size],
      className
    )}
    aria-label="Loading"
  />
);

export default Spinner;
