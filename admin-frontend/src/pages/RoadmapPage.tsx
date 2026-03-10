import { AdminLayout } from '@/layouts/AdminLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card';
import { Badge } from '@/shared/components/ui/badge';
import { Sparkles, CheckCircle, Clock, AlertCircle } from 'lucide-react';

const roadmapItems = [
  { title: 'Dashboard with stats', status: 'done', priority: 1 },
  { title: 'New UI with golden accents', status: 'done', priority: 2 },
  { title: 'Collapsible sidebar navigation', status: 'done', priority: 3 },
  { title: 'Bulk import/export', status: 'planned', priority: 4 },
  { title: 'User management', status: 'planned', priority: 5 },
  { title: 'Cascade delete warnings', status: 'planned', priority: 6 },
  { title: 'Audit trail', status: 'planned', priority: 7 },
  { title: 'Global search', status: 'planned', priority: 8 },
  { title: 'Data visualization', status: 'planned', priority: 9 },
  { title: 'Duplicate detection', status: 'planned', priority: 10 },
  { title: '2FA / Advanced auth', status: 'planned', priority: 11 },
];

const statusConfig = {
  done: { icon: CheckCircle, label: 'Done', class: 'bg-success/20 text-success' },
  'in-progress': { icon: Clock, label: 'In Progress', class: 'bg-warning/20 text-warning' },
  planned: { icon: AlertCircle, label: 'Planned', class: 'bg-muted text-muted-foreground' },
};

export default function RoadmapPage() {
  return (
    <AdminLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="text-center">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl gold-gradient mb-4">
            <Sparkles className="w-6 h-6 text-primary-foreground" />
          </div>
          <h1 className="text-2xl font-bold">Roadmap & Next Steps</h1>
          <p className="text-muted-foreground mt-2">Planned features and improvements</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Feature Roadmap</CardTitle>
            <CardDescription>Priority-ordered development plan</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {roadmapItems.map((item) => {
                const config = statusConfig[item.status as keyof typeof statusConfig];
                const Icon = config.icon;
                return (
                  <div key={item.title} className="flex items-center justify-between p-3 rounded-lg bg-secondary/30">
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-medium text-muted-foreground w-6">#{item.priority}</span>
                      <span className="font-medium">{item.title}</span>
                    </div>
                    <Badge className={config.class}>
                      <Icon className="w-3 h-3 mr-1" />
                      {config.label}
                    </Badge>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      </div>
    </AdminLayout>
  );
}
