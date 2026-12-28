"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Scale } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BillCategory } from "@/lib/types";
import { statusLabel } from "@/lib/format";
import { Badge, Card, Skeleton, statusBadgeVariant } from "@/components/ui/primitives";

interface GovSource {
  id: string;
  name: string;
  authority: string;
  base_url: string;
  jurisdiction: string;
  sync_mode: string;
  notes?: string | null;
}

export default function TaxIntelligencePage() {
  const { data: categories = [], isLoading } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  const { data: sources = [] } = useQuery<GovSource[]>({
    queryKey: ["gov-sources"],
    queryFn: () => apiFetch("/regulations/sources"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Tax Intelligence &amp; Coverage Matrix</h1>
        <p className="text-sm text-[var(--foreground-muted)]">
          Honest disclosure of which Indian bill categories have strong statutory rules versus arithmetic-only checks.
        </p>
      </div>

      <Card className="p-5 bg-[#0B1F3A] text-white border-none">
        <div className="flex items-start gap-3">
          <Scale className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
          <div className="space-y-1 text-sm">
            <h2 className="font-bold">GST 2.0 Effective-Date Cutover (22 September 2025)</h2>
            <p className="text-xs text-slate-300 leading-relaxed">
              Following the 56th GST Council Meeting, India transitioned to a simplified framework (Nil / 5% / 18% / 40% demerit slab). Invoices dated before 2025-09-22 are checked against pre-GST 2.0 rules (e.g., hotel rooms ≤ ₹7,500 at 12%), while invoices from 2025-09-22 onward apply GST 2.0 rules (e.g., hotel rooms ≤ ₹7,500 at 5% without ITC; eligible individual life/health insurance exempt).
            </p>
          </div>
        </div>
      </Card>

      {isLoading ? (
        <Skeleton className="h-72" />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-[var(--surface-muted)]/60 border-b border-[var(--border)]">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold">Category</th>
                  <th className="text-left px-4 py-3 font-semibold">Coverage</th>
                  <th className="text-left px-4 py-3 font-semibold">Jurisdiction Scope</th>
                  <th className="text-left px-4 py-3 font-semibold">Notes &amp; Limitations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {categories.map((c) => (
                  <tr key={c.key} className="hover:bg-[var(--surface-muted)]/30">
                    <td className="px-4 py-3 font-semibold whitespace-nowrap">{c.label_en}</td>
                    <td className="px-4 py-3"><Badge variant={statusBadgeVariant(c.coverage_status)}>{statusLabel(c.coverage_status)}</Badge></td>
                    <td className="px-4 py-3 text-[var(--foreground-muted)] whitespace-nowrap">{c.jurisdiction_scope}</td>
                    <td className="px-4 py-3 text-[var(--foreground-muted)] leading-relaxed">{c.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <div>
        <h2 className="text-lg font-bold mb-3">Connected Public Reference Portals</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {sources.map((s) => (
            <Card key={s.id} className="p-4 flex flex-col justify-between gap-2">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-bold">{s.name}</h3>
                  <Badge variant="neutral">{s.sync_mode.replace("_", " ")}</Badge>
                </div>
                <p className="text-xs text-[var(--foreground-muted)] mt-0.5">{s.authority}</p>
                {s.notes && <p className="text-[11px] text-[var(--foreground-muted)] mt-2 leading-relaxed">{s.notes}</p>}
              </div>
              <a href={s.base_url} target="_blank" rel="noopener noreferrer" className="text-xs font-semibold text-emerald-700 dark:text-emerald-400 inline-flex items-center gap-1 hover:underline">
                Visit Portal <ExternalLink className="h-3 w-3" />
              </a>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
