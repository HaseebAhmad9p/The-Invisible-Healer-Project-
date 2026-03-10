import { Loader2 } from "lucide-react";

type PrescriptionLoadingOverlayProps = {
  open: boolean;
};

const PrescriptionLoadingOverlay = ({ open }: PrescriptionLoadingOverlayProps) => {
  if (!open) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-[70] bg-[hsl(var(--overlay))] backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-center shadow-[var(--shadow-elevated)]">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-[hsl(var(--accent-200)/0.16)]">
          <Loader2 className="h-7 w-7 animate-spin text-[hsl(var(--accent-100))]" />
        </div>
        <p className="mt-4 text-base font-semibold text-[hsl(var(--text-primary))]">Preparing Your Prescription</p>
        <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
          Please wait while I am going to suggest your prescription.
        </p>
      </div>
    </div>
  );
};

export default PrescriptionLoadingOverlay;
