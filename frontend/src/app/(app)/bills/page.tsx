"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Search, Trash2, ScanLine, FileText, Copy } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BillCategory, BillSummary } from "@/lib/types";
import { formatINR, formatIndianDate, statusLabel } from "@/lib/format";
import { Badge, Button, Card, EmptyState, Input, Select, Skeleton, statusBadgeVariant } from "@/components/ui/primitives";

function BillsHistoryInner() {
  const params = useSearchParams();
  const qc = useQueryClient();
  const [search, setSearch] = useState(params.get("search") || "");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");

  const { data: categories = [] } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  const qs = new URLSearchParams();
  if (search) qs.set("search", search);
  if (category) qs.set("category", category);
  if (status) qs.set("status", status);

  const { data: bills = [], isLoading } = useQuery<BillSummary[]>({
    queryKey: ["bills", search, category, status],
    queryFn: () => apiFetch(`/bills?${qs.toString()}`),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/bills/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Bill and stored file deleted.");
      qc.invalidateQueries({ queryKey: ["bills"] });
      qc.invalidateQueries({ queryKey: ["analytics-summary"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Bill History</h1>
          <p className="text-sm text-[var(--foreground-muted)]">Search, filter, inspect, or delete your private uploaded bills.</p>
        </div>
        <Link href="/scan"><Button variant="emerald"><ScanLine className="h-4 w-4" />Scan Bill</Button></Link>
      </div>

      <Card className="p-4 grid sm:grid-cols-4 gap-3">
        <div className="sm:col-span-2 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--foreground-muted)]" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search merchant, GSTIN, invoice #…" className="pl-9" />
        </div>
        <Select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.key} value={c.key}>{c.label_en}</option>)}
        </Select>
        <Select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="analyzed">Checked</option>
          <option value="needs_review">Needs a Quick Check</option>
          <option value="processing">Checking…</option>
          <option value="failed">Couldn&apos;t Read Bill</option>
        </Select>
      </Card>

      {isLoading ? (
        <Skeleton className="h-64" />
      ) : bills.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No matching bills"
          description="Upload a document or adjust your search filters."
          action={<Link href="/scan"><Button variant="emerald">Scan a Bill</Button></Link>}
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-[var(--surface-muted)]/60 border-b border-[var(--border)] text-xs text-[var(--foreground-muted)]">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold">Bill / Shop</th>
                  <th className="text-left px-4 py-3 font-semibold">Type</th>
                  <th className="text-left px-4 py-3 font-semibold">Date</th>
                  <th className="text-right px-4 py-3 font-semibold">Total</th>
                  <th className="text-right px-4 py-3 font-semibold">Check Depth</th>
                  <th className="text-left px-4 py-3 font-semibold">Result</th>
                  <th className="px-4 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {bills.map((b) => (
                  <tr key={b.id} className="hover:bg-[var(--surface-muted)]/40">
                    <td className="px-4 py-3">
                      <Link href={`/bills/${b.id}`} className="font-semibold hover:text-emerald-700 dark:hover:text-emerald-400">
                        {b.merchant_name || b.title}
                      </Link>
                      <div className="flex items-center gap-2 text-xs text-[var(--foreground-muted)]">
                        {b.invoice_number && <span className="font-mono">#{b.invoice_number}</span>}
                        {b.duplicate_of_bill_id && (
                          <Badge variant="amber"><Copy className="h-3 w-3" />Possible Duplicate</Badge>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs capitalize">{b.category.replace("_", " ")}</td>
                    <td className="px-4 py-3 text-xs text-[var(--foreground-muted)] whitespace-nowrap">{formatIndianDate(b.invoice_date)}</td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums font-medium">{formatINR(b.grand_total)}</td>
                    <td className="px-4 py-3 text-right text-xs font-mono tabular-nums">
                      {b.evidence_coverage_percent != null ? `${b.evidence_coverage_percent}%` : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={statusBadgeVariant(b.latest_assessment || b.status)}>
                        {statusLabel(b.latest_assessment || b.status)}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <Link href={`/bills/${b.id}`}>
                        <Button variant="outline" size="sm" className="mr-1.5">View Details</Button>
                      </Link>
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label="Delete bill"
                        onClick={() => {
                          if (confirm(`Delete "${b.title}" and its stored document?`)) deleteMut.mutate(b.id);
                        }}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}

export default function BillsPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <BillsHistoryInner />
    </Suspense>
  );
}
