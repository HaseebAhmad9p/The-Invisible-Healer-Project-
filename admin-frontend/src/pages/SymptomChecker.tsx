import Navigation from "@/shared/components/Navigation";
import { Search, AlertCircle, CheckCircle } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { useState } from "react";
import PublicShell from "@/layouts/PublicShell";

const SymptomChecker = () => {
  const [symptoms, setSymptoms] = useState("");

  const commonSymptoms = [
    "Headache",
    "Fatigue",
    "Stress",
    "Insomnia",
    "Muscle Tension",
    "Anxiety",
    "Low Energy",
    "Digestive Issues",
  ];

  return (
    <PublicShell nav={<Navigation />}>
      <main className="container mx-auto px-6 py-12">
        <div className="max-w-4xl mx-auto">
          <div className="mb-8 animate-fade-in">
            <h2 className="text-[36px] font-semibold leading-[1.15] mb-2 text-[hsl(var(--text-primary))]">Symptom Checker</h2>
            <p className="text-sm text-[hsl(var(--text-secondary))]">Understand your body's signals with AI guidance</p>
          </div>

          {/* Input Section */}
          <div className="card-premium mb-8 animate-fade-in">
            <div className="space-y-6">
              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Describe Your Symptoms</label>
                <Textarea
                  value={symptoms}
                  onChange={(e) => setSymptoms(e.target.value)}
                  placeholder="Tell us what you're experiencing... Be as detailed as possible."
                  className="min-h-[120px]"
                />
              </div>

              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Common Symptoms</label>
                <div className="flex flex-wrap gap-2">
                  {commonSymptoms.map((symptom, index) => (
                    <button
                      key={index}
                      onClick={() => setSymptoms(prev => prev + (prev ? ", " : "") + symptom.toLowerCase())}
                      className="px-[14px] py-[6px] rounded-[20px] bg-[hsl(var(--surface-600))] border border-[hsl(var(--stroke-200))] text-xs text-[hsl(var(--text-secondary))] transition-colors hover:bg-[hsl(var(--surface-500))]"
                    >
                      {symptom}
                    </button>
                  ))}
                </div>
              </div>

              <Button className="w-full">
                <Search className="w-5 h-5 mr-2" />
                Analyze Symptoms
              </Button>
            </div>
          </div>

          {/* Results Section - Placeholder */}
          <div className="grid md:grid-cols-2 gap-6">
            <div className="card-premium animate-fade-in" style={{ animationDelay: "0.1s" }}>
              <div className="flex items-start gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-[hsl(var(--accent-100)/0.1)] flex items-center justify-center flex-shrink-0">
                  <CheckCircle className="w-5 h-5 text-[hsl(var(--accent-100))]" />
                </div>
                <div>
                  <h3 className="text-[20px] font-semibold mb-1 text-[hsl(var(--text-primary))]">Wellness Insights</h3>
                  <p className="text-sm text-[hsl(var(--text-secondary))]">
                    Your symptoms will be analyzed here with personalized healing recommendations
                  </p>
                </div>
              </div>
            </div>

            <div className="card-premium animate-fade-in" style={{ animationDelay: "0.2s" }}>
              <div className="flex items-start gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-[hsl(var(--warning)/0.1)] flex items-center justify-center flex-shrink-0">
                  <AlertCircle className="w-5 h-5 text-[hsl(var(--warning))]" />
                </div>
                <div>
                  <h3 className="text-[20px] font-semibold mb-1 text-[hsl(var(--text-primary))]">Recommended Actions</h3>
                  <p className="text-sm text-[hsl(var(--text-secondary))]">
                    Personalized healing routines and practices based on your symptoms
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Disclaimer */}
          <div className="mt-8 card-premium bg-muted/20 animate-fade-in" style={{ animationDelay: "0.3s" }}>
            <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
              <span className="font-medium text-[hsl(var(--text-primary))]">Important:</span> This tool is for wellness guidance only and does not replace professional medical advice. 
              Please consult healthcare providers for medical concerns.
            </p>
          </div>
        </div>
      </main>
    </PublicShell>
  );
};

export default SymptomChecker;
