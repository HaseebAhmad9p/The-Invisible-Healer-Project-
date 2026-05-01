import { Badge } from '@/shared/components/ui/badge';
import { cn } from '@/lib/utils';

type Status = 'draft' | 'published' | 'deprecated' | 'active' | 'inactive';
type Severity = 'mild' | 'moderate' | 'severe' | 'critical';
type Urgency = 'low' | 'medium' | 'high' | 'urgent' | 'emergency' | 'clinician_soon';

interface StatusBadgeProps {
  status: Status;
}

interface SeverityBadgeProps {
  severity: Severity;
}

interface UrgencyBadgeProps {
  urgency: Urgency;
}

const statusStyles: Record<Status, string> = {
  draft: 'bg-muted text-muted-foreground',
  published: 'bg-success/20 text-success border-success/30',
  deprecated: 'bg-muted/50 text-muted-foreground/60',
  active: 'bg-success/20 text-success border-success/30',
  inactive: 'bg-muted text-muted-foreground',
};

const severityStyles: Record<Severity, string> = {
  mild: 'bg-severity-mild/20 text-severity-mild border-severity-mild/30',
  moderate: 'bg-severity-moderate/20 text-severity-moderate border-severity-moderate/30',
  severe: 'bg-severity-severe/20 text-severity-severe border-severity-severe/30',
  critical: 'bg-severity-critical/20 text-severity-critical border-severity-critical/30',
};

const urgencyStyles: Record<Urgency, string> = {
  low: 'bg-urgency-low/20 text-urgency-low border-urgency-low/30',
  medium: 'bg-urgency-medium/20 text-urgency-medium border-urgency-medium/30',
  high: 'bg-urgency-high/20 text-urgency-high border-urgency-high/30',
  urgent: 'bg-urgency-high/20 text-urgency-high border-urgency-high/30',
  emergency: 'bg-urgency-emergency/20 text-urgency-emergency border-urgency-emergency/30',
  clinician_soon: 'bg-urgency-medium/20 text-urgency-medium border-urgency-medium/30',
};

export function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <Badge variant="outline" className={cn('capitalize', statusStyles[status])}>
      {status}
    </Badge>
  );
}

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <Badge variant="outline" className={cn('capitalize', severityStyles[severity])}>
      {severity}
    </Badge>
  );
}

export function UrgencyBadge({ urgency }: UrgencyBadgeProps) {
  const displayText = urgency === 'clinician_soon' ? 'Clinician Soon' : urgency;
  return (
    <Badge variant="outline" className={cn('capitalize', urgencyStyles[urgency])}>
      {displayText}
    </Badge>
  );
}
