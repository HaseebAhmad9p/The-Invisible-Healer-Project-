import { Stethoscope, Brain, ArrowRight, Lock } from "lucide-react";

type CaseSelectorProps = {
  onSelectCase: (caseNumber: 1 | 2) => void;
};

const CaseSelector = ({ onSelectCase }: CaseSelectorProps) => {
  return (
    <div className="relative flex flex-col items-center justify-center min-h-[60vh] px-4 py-10">
      <div className="relative w-full max-w-4xl">
        <div className="text-center mb-10 space-y-3 animate-ease-rise">
          <div className="inline-flex items-center gap-2 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700)/0.75)] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] shadow-[var(--shadow-base)]">
            <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--status-success))]" />
            Choose a path to get started
          </div>
          <h2 className="text-2xl sm:text-3xl font-semibold text-[hsl(var(--text-primary))]">
            How can I help you today?
          </h2>
          <p className="text-sm text-[hsl(var(--text-secondary))] max-w-md mx-auto">
            Choose the option that best describes your situation.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          {/* Case 1: User knows their health issue */}
          <button
            type="button"
            onClick={() => onSelectCase(1)}
            className="group flex h-full flex-col rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-left shadow-[var(--shadow-base)] transition-all hover:-translate-y-1 hover:shadow-[var(--shadow-elevated)] hover:border-[hsl(var(--brand-primary)/0.5)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] animate-ease-rise"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-2xl bg-[hsl(var(--brand-primary)/0.12)] border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--brand-primary))] shrink-0">
                  <Stethoscope className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                    Remedies focus
                  </p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--status-success-soft))] px-2.5 py-1 text-xs font-medium text-[hsl(var(--text-secondary))]">
                <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--status-success))]" />
                Available
              </span>
            </div>
            <h3 className="mt-4 text-lg font-semibold text-[hsl(var(--text-primary))]">
              I know my health issue
            </h3>
            <p className="mt-2 text-sm text-[hsl(var(--text-secondary))]">
              You already know what condition you have (e.g., cold, headache, allergies) and want guidance on remedies and products.
            </p>
            <div className="mt-auto pt-5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--brand-primary))]" />
                Remedies and product guidance
              </div>
              <div className="flex items-center gap-2 text-sm text-[hsl(var(--brand-primary))] font-medium group-hover:gap-3 transition-all">
                Get recommendations
                <ArrowRight className="w-4 h-4" />
              </div>
            </div>
          </button>

          {/* Case 2: User doesn't know - Coming Soon */}
          <div
            className="flex h-full flex-col rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-6 text-left opacity-70 cursor-not-allowed shadow-[var(--shadow-base)] animate-ease-rise"
            aria-disabled="true"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-2xl bg-[hsl(var(--surface-600))] border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--text-tertiary))] shrink-0">
                  <Brain className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                    Symptom analysis
                  </p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-600))] px-2.5 py-1 text-xs font-medium text-[hsl(var(--text-tertiary))]">
                <Lock className="w-3 h-3" />
                Coming soon
              </span>
            </div>
            <h3 className="mt-4 text-lg font-semibold text-[hsl(var(--text-tertiary))]">
              I need help identifying
            </h3>
            <p className="mt-2 text-sm text-[hsl(var(--text-tertiary))]">
              Describe your symptoms and let our AI help identify possible conditions and suggest next steps.
            </p>
            <div className="mt-auto pt-5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--text-tertiary))]" />
                Symptom analysis and next steps
              </div>
              <div className="flex items-center gap-2 text-sm text-[hsl(var(--text-tertiary))] font-medium">
                Symptom analysis
                <ArrowRight className="w-4 h-4" />
              </div>
            </div>
          </div>
        </div>

        <div className="mt-8 flex justify-center">
          <div className="max-w-2xl rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800)/0.7)] px-5 py-3 text-center text-xs text-[hsl(var(--text-tertiary))]">
            This is for educational purposes only. Always consult a healthcare professional for medical advice.
          </div>
        </div>
      </div>
    </div>
  );
};

export default CaseSelector;
