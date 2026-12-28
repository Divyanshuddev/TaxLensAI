"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { RefreshCw, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Button, Card } from "@/components/ui/primitives";

export default function AdminPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<"overview" | "rules" | "providers" | "feedback" | "logs">("overview");

  const { data: overview, isError } = useQuery<{
    total_users: number;
    total_rules: number;
    pending_rules: number;
    failed_jobs: number;
    open_feedback: number;
    total_ai_tokens: number;
    total_estimated_cost_usd: number;
    privacy_notice: string;
  }>({
    queryKey: ["admin-overview"],
    queryFn: () => apiFetch("/admin/overview"),
    retry: false,
  });

  const { data: rules = [] } = useQuery<Array<{ id: string; code: string; title: string; review_status: string; is_active: boolean; current_version: number }>>({
    queryKey: ["admin-rules"],
    queryFn: () => apiFetch("/admin/rules"),
    enabled: !isError && tab === "rules",
  });

  const { data: providersData } = useQuery<{
    providers: Array<{ provider_key: string; display_name: string; is_enabled: boolean; model_name?: string; has_stored_key: boolean }>;
    health: Array<{ provider: string; status: string; detail: string }>;
  }>({
    queryKey: ["admin-providers"],
    queryFn: () => apiFetch("/admin/providers"),
    enabled: !isError && tab === "providers",
  });

  const { data: feedback = [] } = useQuery<Array<{ id: string; subject: string; email?: string; category: string; message: string; status: string }>>({
    queryKey: ["admin-feedback"],
    queryFn: () => apiFetch("/admin/feedback"),
    enabled: !isError && tab === "feedback",
  });

  const { data: logs = [] } = useQuery<Array<{ id: string; action: string; outcome: string; created_at: string }>>({
    queryKey: ["admin-logs"],
    queryFn: () => apiFetch("/admin/audit-logs"),
    enabled: !isError && tab === "logs",
  });

  const syncMut = useMutation({
    mutationFn: () => apiFetch("/admin/sources/sync", { method: "POST" }),
    onSuccess: () => toast.success("Government source sync check complete."),
    onError: (e: Error) => toast.error(e.message),
  });

  const ruleReviewMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) =>
      apiFetch(`/admin/rules/${id}/review`, { method: "POST", body: JSON.stringify({ action }) }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-rules"] });
      toast.success("Rule updated.");
    },
  });

  if (isError) {
    return (
      <Card className="p-8 text-center max-w-lg mx-auto space-y-2">
        <ShieldAlert className="h-8 w-8 text-amber-600 mx-auto" />
        <h1 className="text-lg font-bold">Administrator Access Required</h1>
        <p className="text-xs text-[var(--foreground-muted)]">
          This area is restricted to Tax Reviewer and Administrator roles. Set BOOTSTRAP_ADMIN_EMAIL / BOOTSTRAP_ADMIN_PASSWORD in backend environment variables to bootstrap an admin account.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Administration Console</h1>
          <p className="text-xs text-[var(--foreground-muted)]">{overview?.privacy_notice}</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => syncMut.mutate()} disabled={syncMut.isPending}>
          <RefreshCw className="h-3.5 w-3.5" /> Sync Gov Sources
        </Button>
      </div>

      <div className="flex gap-2 border-b border-[var(--border)] overflow-x-auto">
        {(["overview", "rules", "providers", "feedback", "logs"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-3.5 py-2 text-xs font-semibold border-b-2 capitalize cursor-pointer ${
              tab === t ? "border-emerald-600 text-emerald-700 dark:text-emerald-400" : "border-transparent text-[var(--foreground-muted)]"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "overview" && overview && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            ["Active Users", overview.total_users],
            ["Total Rules", overview.total_rules],
            ["Pending Rule Reviews", overview.pending_rules],
            ["Failed Jobs", overview.failed_jobs],
            ["Open Feedback", overview.open_feedback],
            ["AI Tokens Used", overview.total_ai_tokens],
            ["Estimated AI Cost (USD)", `$${overview.total_estimated_cost_usd.toFixed(4)}`],
          ].map(([lbl, val]) => (
            <Card key={String(lbl)} className="p-4">
              <p className="text-xs text-[var(--foreground-muted)]">{lbl}</p>
              <p className="mt-1 text-2xl font-bold font-mono tabular-nums">{val}</p>
            </Card>
          ))}
        </div>
      )}

      {tab === "rules" && (
        <Card className="divide-y divide-[var(--border)]">
          {rules.map((r) => (
            <div key={r.id} className="p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div>
                <p className="font-semibold">{r.title}</p>
                <p className="font-mono text-[var(--foreground-muted)]">{r.code} · v{r.current_version} · {r.review_status}</p>
              </div>
              <div className="flex gap-1.5">
                <Button size="sm" variant="emerald" onClick={() => ruleReviewMut.mutate({ id: r.id, action: "approve" })}>Approve</Button>
                <Button size="sm" variant="outline" onClick={() => ruleReviewMut.mutate({ id: r.id, action: r.is_active ? "disable" : "enable" })}>
                  {r.is_active ? "Disable" : "Enable"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => ruleReviewMut.mutate({ id: r.id, action: "archive" })}>Archive</Button>
              </div>
            </div>
          ))}
        </Card>
      )}

      {tab === "providers" && providersData && (
        <div className="space-y-3">
          {providersData.providers.map((p) => (
            <Card key={p.provider_key} className="p-4 flex items-center justify-between text-xs">
              <div>
                <p className="font-semibold">{p.display_name}</p>
                <p className="text-[var(--foreground-muted)]">{p.model_name || "API Integration"}</p>
              </div>
              <Badge variant={p.is_enabled || p.has_stored_key ? "emerald" : "neutral"}>
                {p.is_enabled || p.has_stored_key ? "Configured" : "Not Configured"}
              </Badge>
            </Card>
          ))}
        </div>
      )}

      {tab === "feedback" && (
        <div className="space-y-3">
          {feedback.map((f) => (
            <Card key={f.id} className="p-4 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold">{f.subject}</span>
                <Badge variant="neutral">{f.category} · {f.status}</Badge>
              </div>
              <p className="text-[var(--foreground-muted)]">{f.message}</p>
            </Card>
          ))}
        </div>
      )}

      {tab === "logs" && (
        <Card className="divide-y divide-[var(--border)] text-xs font-mono">
          {logs.map((l) => (
            <div key={l.id} className="px-4 py-2.5 flex justify-between gap-2">
              <span>{l.action}</span>
              <span className="text-[var(--foreground-muted)]">{l.outcome} · {new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
