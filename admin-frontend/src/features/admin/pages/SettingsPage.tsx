import { useEffect, useMemo, useState } from "react";

import { AdminLayout } from "@/layouts/AdminLayout";
import { adminApi } from "@/features/admin/api/adminApi";
import type { FollowupPolicyConfig } from "@/features/admin/types";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Input } from "@/shared/components/ui/input";
import { Switch } from "@/shared/components/ui/switch";
import { Loader2, Save } from "lucide-react";

const DEFAULT_POLICY: FollowupPolicyConfig = {
  max_depth: 18,
  target_word_limit: 300,
  hard_word_limit: 350,
  enable_clarifying_fallback: true,
  enable_repeat_escalation: true,
  enable_suggestions: true,
  updated_at: null,
};

export default function SettingsPage() {
  const [policy, setPolicy] = useState<FollowupPolicyConfig>(DEFAULT_POLICY);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await adminApi.getFollowupPolicy();
        if (active) {
          setPolicy({
            ...DEFAULT_POLICY,
            ...data,
          });
        }
      } catch (err) {
        if (active) {
          const message = err instanceof Error ? err.message : "Failed to load settings.";
          setError(message);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    void load();
    return () => {
      active = false;
    };
  }, []);

  const updatedAtLabel = useMemo(() => {
    if (!policy.updated_at) return "Never updated";
    const parsed = new Date(policy.updated_at);
    if (Number.isNaN(parsed.getTime())) return "Unknown";
    return parsed.toLocaleString();
  }, [policy.updated_at]);

  const savePolicy = async () => {
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const targetWordLimit = Math.max(120, Math.min(policy.target_word_limit, 350));
      const hardWordLimit = Math.max(targetWordLimit, Math.min(policy.hard_word_limit, 350));

      const updated = await adminApi.updateFollowupPolicy({
        max_depth: Math.max(1, Math.min(policy.max_depth, 50)),
        target_word_limit: targetWordLimit,
        hard_word_limit: hardWordLimit,
        enable_clarifying_fallback: policy.enable_clarifying_fallback,
        enable_repeat_escalation: policy.enable_repeat_escalation,
        enable_suggestions: policy.enable_suggestions,
      });
      setPolicy({ ...DEFAULT_POLICY, ...updated });
      setSuccess("Follow-up policy saved.");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to save settings.";
      setError(message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AdminLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Settings</h1>
          <p className="text-muted-foreground">Runtime controls for follow-up quality and safety.</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Follow-Up Policy</CardTitle>
            <CardDescription>
              Configure depth limits, response length, and fallback behavior for post-recommendation follow-up.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {loading ? (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading settings...
              </div>
            ) : (
              <>
                <div className="grid gap-4 md:grid-cols-3">
                  <div>
                    <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Max Follow-Up Depth</label>
                    <Input
                      type="number"
                      min={1}
                      max={50}
                      value={policy.max_depth}
                      onChange={(event) =>
                        setPolicy((prev) => ({ ...prev, max_depth: Number(event.target.value) || 1 }))
                      }
                    />
                  </div>
                  <div>
                    <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Target Word Limit</label>
                    <Input
                      type="number"
                      min={120}
                      max={350}
                      value={policy.target_word_limit}
                      onChange={(event) =>
                        setPolicy((prev) => ({ ...prev, target_word_limit: Number(event.target.value) || 120 }))
                      }
                    />
                  </div>
                  <div>
                    <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Hard Word Limit</label>
                    <Input
                      type="number"
                      min={120}
                      max={350}
                      value={policy.hard_word_limit}
                      onChange={(event) =>
                        setPolicy((prev) => ({ ...prev, hard_word_limit: Number(event.target.value) || 120 }))
                      }
                    />
                  </div>
                </div>

                <div className="grid gap-4 md:grid-cols-3">
                  <div className="flex items-center justify-between rounded-[var(--radius-base)] border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] px-4 py-3">
                    <div>
                      <p className="text-sm font-medium">Clarifying Fallback</p>
                      <p className="text-xs text-muted-foreground">Ask targeted clarifying questions on vague prompts.</p>
                    </div>
                    <Switch
                      checked={policy.enable_clarifying_fallback}
                      onCheckedChange={(checked) => setPolicy((prev) => ({ ...prev, enable_clarifying_fallback: checked }))}
                    />
                  </div>

                  <div className="flex items-center justify-between rounded-[var(--radius-base)] border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] px-4 py-3">
                    <div>
                      <p className="text-sm font-medium">Repeat Escalation</p>
                      <p className="text-xs text-muted-foreground">Shorten repeated answers and add reference link.</p>
                    </div>
                    <Switch
                      checked={policy.enable_repeat_escalation}
                      onCheckedChange={(checked) => setPolicy((prev) => ({ ...prev, enable_repeat_escalation: checked }))}
                    />
                  </div>

                  <div className="flex items-center justify-between rounded-[var(--radius-base)] border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] px-4 py-3">
                    <div>
                      <p className="text-sm font-medium">Suggested Bubbles</p>
                      <p className="text-xs text-muted-foreground">Send dynamic follow-up suggestion chips to chat UI.</p>
                    </div>
                    <Switch
                      checked={policy.enable_suggestions}
                      onCheckedChange={(checked) => setPolicy((prev) => ({ ...prev, enable_suggestions: checked }))}
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between gap-4">
                  <p className="text-xs text-muted-foreground">Last updated: {updatedAtLabel}</p>
                  <Button onClick={savePolicy} disabled={saving}>
                    {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                    Save Policy
                  </Button>
                </div>

                {error && (
                  <div className="rounded-[var(--radius-base)] border border-[hsl(var(--status-error))]/40 bg-[hsl(var(--status-error))]/10 px-4 py-3 text-sm text-[hsl(var(--status-error))]">
                    {error}
                  </div>
                )}
                {success && (
                  <div className="rounded-[var(--radius-base)] border border-[hsl(var(--status-success))]/40 bg-[hsl(var(--status-success))]/10 px-4 py-3 text-sm text-[hsl(var(--status-success))]">
                    {success}
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </AdminLayout>
  );
}

