import { ClipboardList, Sparkles } from "lucide-react";
import { Button } from "@/shared/components/ui/button";

type PrescriptionLaunchCardProps = {
  onOpen: () => void;
  productCount: number;
  remedyCount: number;
};

const PrescriptionLaunchCard = ({ onOpen, productCount, remedyCount }: PrescriptionLaunchCardProps) => {
  return (
    <div className="rounded-2xl border border-[hsl(var(--accent-200)/0.4)] bg-[linear-gradient(135deg,hsl(var(--surface-700)),hsl(var(--surface-600)))] p-4 shadow-[var(--shadow-brand)]">
      <div className="flex items-start gap-3">
        <div className="mt-1 flex h-10 w-10 items-center justify-center rounded-xl bg-[hsl(var(--accent-200)/0.18)]">
          <ClipboardList className="h-5 w-5 text-[hsl(var(--accent-100))]" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Your Prescription Is Ready</p>
          <p className="text-xs text-[hsl(var(--text-secondary))] mt-1">
            {productCount} product{productCount === 1 ? "" : "s"} and {remedyCount} {remedyCount === 1 ? "remedy" : "remedies"}.
            Open the popup to view your recommendations.
          </p>
          <Button
            type="button"
            variant="secondary"
            onClick={onOpen}
            className="mt-3 gap-2 border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-500))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-600))]"
          >
            <Sparkles className="h-4 w-4" />
            Open Prescription
          </Button>
        </div>
      </div>
    </div>
  );
};

export default PrescriptionLaunchCard;
