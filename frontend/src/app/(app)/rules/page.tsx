"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Search, Bookmark, ExternalLink, History } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { BillCategory, GovernmentRule } from "@/lib/types";
import { Badge, Button, Card, Input, Select, Skeleton } from "@/components/ui/primitives";

export default function RulesExplorerPage() {
  const { lang } = useI18n();
  const qc = useQueryClient();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [effectiveOn, setEffectiveOn] = useState("");
  const [includeSuperseded, setIncludeSuperseded] = useState(false);
  const [versionsFor, setVersionsFor] = useState<{ title: string; items: Array<{ version_number: number; change_summary?: string | null; created_at: string }> } | null>(null);

  const { data: categories = [] } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  const { data: searchResults = [], isLoading } = useQuery<Array<{ rule: GovernmentRule; relevance_score: number }>>({
    queryKey: ["regulations-search", query, category, effectiveOn, includeSuperseded],
    queryFn: () =>
      apiFetch("/regulations/search", {
        method: "POST",
        body: JSON.stringify({
          query,
          category: category || null,
          effective_on: effectiveOn || null,
          include_superseded: includeSuperseded,
          limit: 50,
        }),
      }),
  });

  const bmMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/regulations/${id}/bookmark`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["regulations-search"] }),
    onError: () => toast.info("Sign in to bookmark government regulations."),
  });

  const openVersions = async (r: GovernmentRule) => {
    const items = await apiFetch<Array<{ version_number: number; change_summary?: string | null; created_at: string }>>(`/regulations/${r.id}/versions`);
    setVersionsFor({ title: r.title, items });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Government Rules Explorer</h1>
        <p className="text-sm text-[var(--foreground-muted)]">
          Search verified Indian GST 1.0, GST 2.0 (effective 22 Sep 2025), CCPA, and Legal Metrology regulations with official links and English/Hindi summaries.
        </p>
      </div>

      <Card className="p-4 grid sm:grid-cols-4 gap-3 items-center">
        <div className="sm:col-span-2 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--foreground-muted)]" />
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search notification #, SAC/HSN, keyword…" className="pl-9" />
        </div>
        <Select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.key} value={c.key}>{c.label_en}</option>)}
        </Select>
        <Input type="date" value={effectiveOn} onChange={(e) => setEffectiveOn(e.target.value)} title="Effective on date" />
        <label className="sm:col-span-4 flex items-center gap-2 text-xs text-[var(--foreground-muted)] cursor-pointer">
          <input type="checkbox" checked={includeSuperseded} onChange={(e) => setIncludeSuperseded(e.target.checked)} />
          Include archived / superseded historical rules (e.g., pre-GST 2.0 slabs)
        </label>
      </Card>

      {isLoading ? (
        <div className="space-y-3"><Skeleton className="h-32" /><Skeleton className="h-32" /></div>
      ) : (
        <div className="space-y-4">
          {searchResults.length === 0 ? (
            <Card className="p-8 text-center text-sm text-[var(--foreground-muted)]">
              No rules matched your filters.
            </Card>
          ) : (
            searchResults.map(({ rule }) => (
              <Card key={rule.id} className="p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={rule.supersession_status === "superseded" ? "neutral" : "emerald"}>
                        {rule.supersession_status === "superseded" ? "Superseded" : "Active"}
                      </Badge>
                      <Badge variant="navy" className="capitalize">{rule.category.replace("_", " ")}</Badge>
                      {rule.tax_rate_percent != null && (
                        <Badge variant="amber">{Number(rule.tax_rate_percent)}% Rate</Badge>
                      )}
                      {rule.freshness_label && (
                        <Badge variant="neutral">Source: {rule.freshness_label}</Badge>
                      )}
                    </div>
                    <h2 className="text-base font-bold">{rule.title}</h2>
                    <p className="text-xs text-[var(--foreground-muted)]">
                      {rule.issuing_authority} · <span className="font-mono">{rule.notification_number || rule.code}</span> · Effective: {rule.effective_start_date} {rule.effective_end_date ? `to ${rule.effective_end_date}` : "onwards"}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Button variant="ghost" size="sm" onClick={() => openVersions(rule)}>
                      <History className="h-3.5 w-3.5" /> v{rule.current_version}
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => bmMut.mutate(rule.id)} aria-label="Bookmark rule">
                      <Bookmark className={`h-4 w-4 ${rule.is_bookmarked ? "fill-emerald-600 text-emerald-600" : ""}`} />
                    </Button>
                  </div>
                </div>

                <p className="text-sm leading-relaxed">
                  {lang === "hi" && rule.summary_hi ? rule.summary_hi : rule.summary_en}
                </p>

                {rule.conditions_text && (
                  <p className="text-xs text-[var(--foreground-muted)]"><strong>Conditions:</strong> {rule.conditions_text}</p>
                )}
                {rule.exceptions_text && (
                  <p className="text-xs text-[var(--foreground-muted)]"><strong>Exceptions:</strong> {rule.exceptions_text}</p>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[var(--border)] text-xs">
                  <span className="font-mono text-[var(--foreground-muted)]">
                    {rule.hsn_sac_prefixes?.length ? `HSN/SAC: ${rule.hsn_sac_prefixes.join(", ")}` : `Jurisdiction: ${rule.jurisdiction}`}
                  </span>
                  <a href={rule.official_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">
                    Official Reference <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </Card>
            ))
          )}
        </div>
      )}

      {versionsFor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <Card className="w-full max-w-md p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-sm">Version History</h3>
              <Button variant="ghost" size="sm" onClick={() => setVersionsFor(null)}>Close</Button>
            </div>
            <p className="text-xs text-[var(--foreground-muted)]">{versionsFor.title}</p>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {versionsFor.items.map((v) => (
                <div key={v.version_number} className="rounded-lg border border-[var(--border)] p-3 text-xs">
                  <p className="font-semibold">Version {v.version_number}</p>
                  <p className="text-[var(--foreground-muted)] mt-0.5">{v.change_summary || "Snapshot recorded"}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
