import type { ReactNode } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/shared/components/ui/card";

type DetailSectionProps = {
  title: string;
  children: ReactNode;
};

const DetailSection = ({ title, children }: DetailSectionProps) => {
  return (
    <Card className="bg-[hsl(var(--surface-700))] shadow-[var(--shadow-base)]">
      <CardHeader className="pb-3">
        <CardTitle className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-secondary))]">
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent className="pt-0 text-sm text-[hsl(var(--text-primary))]">{children}</CardContent>
    </Card>
  );
};

export default DetailSection;
