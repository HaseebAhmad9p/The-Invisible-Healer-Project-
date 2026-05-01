import { ExternalLink, Stethoscope } from "lucide-react";
import { Link } from "react-router-dom";
import type { PrescriptionRecommendedDoctor } from "@/features/chat/api/prescriptionApi";
import { Button } from "@/shared/components/ui/button";

type DoctorConsultationCardProps = {
  doctor: PrescriptionRecommendedDoctor;
};

const DoctorConsultationCard = ({ doctor }: DoctorConsultationCardProps) => {
  const intro = (doctor.intro || "").trim();
  const department = (doctor.department || "").trim();

  return (
    <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 shadow-[var(--shadow-base)]">
      <div className="flex items-start gap-3">
        <div className="mt-1 flex h-10 w-10 items-center justify-center rounded-xl bg-[hsl(var(--accent-200)/0.14)]">
          <Stethoscope className="h-5 w-5 text-[hsl(var(--accent-200))]" />
        </div>
        <div className="flex-1 min-w-0 space-y-1">
          <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Get consultation with doctor {doctor.name}</p>
          {department && <p className="text-xs text-[hsl(var(--text-secondary))]">Department: {department}</p>}
          {intro && <p className="text-xs text-[hsl(var(--text-tertiary))]">{intro}</p>}

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Button asChild size="sm" variant="secondary" className="border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-500))] text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-600))]">
              <Link to={`/doctors/${doctor.id}`}>View doctor profile</Link>
            </Button>
            {doctor.booking_url && (
              <Button asChild size="sm" variant="outline">
                <a href={doctor.booking_url} target="_blank" rel="noreferrer">
                  Book consultation
                  <ExternalLink className="ml-1 h-3.5 w-3.5" />
                </a>
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DoctorConsultationCard;
