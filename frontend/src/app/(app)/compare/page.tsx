"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { GitCompareArrows, AlertTriangle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BillSummary } from "@/lib/types";
import { formatINR } from "@/lib/format";
import { Badge, Button, Card, EmptyState } from "@/components/ui/primitives";

interface CompareResult {
  bills: Array<{
    id: string;
    title: string;
    merchant_name?: string | null;
    invoice_date?: string | null;
    transaction_state?: string | null;
    subtotal: string;
    tax_total: string;
    effective_tax_percent?: string | null;
    grand_total: string;
    fees: Record<string, string>;
  }>;
  alerts: Array<{ type: string; severity: string; message: string }>;
  item_comparisons: Array<{
    item_name: string;
    unit_price_spread: string;
    occurrences: Array<{ bill_id: string; invoice_date?: string | null; unit_price?: string | null; quantity: string }>;
  }>;
  notes: string[];
}

export default function CompareBillsPage() {
  const [selected, setSelected] = useState<string[]>([]);
  const [result, setResult] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState(false);

  const { data: bills = [] } = useQuery<BillSummary[]>({
    queryKey: ["bills", "compare"],
    queryFn: () => apiFetch("/bills?limit=100"),
  });

  const toggle = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleCompare = async () => {
    if (selected.length < 2) {
      toast.error("Select at least 2 bills to compare.");
      return;
    }
    setLoading(true);
    try {
      const resp = await apiFetch<CompareResult>("/compare", {
        method: "POST",
        body: JSON.stringify({ bill_ids: selected }),
      });
      setResult(resp);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Compare Bills</h1>
          <p className="text-sm text-[var(--foreground-muted)]">
            Spot new fees, effective tax rate shifts, price spreads, and potential duplicate payments across 2 or more bills.
          </p>
        </div>
        <Button variant="emerald" onClick={handleCompare} disabled={loading || selected.length < 2}>
          <GitCompareArrows className="h-4 w-4" />
          Compare Selected ({selected.length})
        </Button>
      </div>

      {bills.length < 2 ? (
        <EmptyState
          icon={<GitCompareArrows className="h-6 w-6" />}
          title="Need at least 2 bills to compare"
          description="Upload two or more invoices (for example, consecutive electricity or telecom bills) to spot hidden fee increases."
        />
      ) : (
        <Card className="p-4">
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5 max-h-64 overflow-y-auto">
            {bills.map((b) => {
              const checked = selected.includes(b.id);
              return (
                <label
                  key={b.id}
                  className={`flex items-start gap-2.5 rounded-lg border p-3 text-xs cursor-pointer transition-colors ${
                    checked ? "border-emerald-600 bg-emerald-50/50 dark:bg-emerald-950/20" : "border-[var(--border)] hover:bg-[var(--surface-muted)]/40"
                  }`}
                >
                  <input type="checkbox" checked={checked} onChange={() => toggle(b.id)} className="mt-0.5" />
                  <div className="min-w-0">
                    <p className="font-semibold truncate">{b.merchant_name || b.title}</p>
                    <p className="text-[var(--foreground-muted)]">{b.invoice_date || "No date"} · {formatINR(b.grand_total)}</p>
                  </div>
                </label>
              );
            })}
          </div>
        </Card>
      )}

      {result && (
        <div className="space-y-4">
          {result.alerts.length > 0 && (
            <div className="space-y-2">
              {result.alerts.map((a, idx) => (
                <div
                  key={idx}
                  className={`rounded-xl border p-3.5 text-xs flex items-start gap-2.5 ${
                    a.severity === "high"
                      ? "border-red-200 bg-red-50/80 text-red-900 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300"
                      : "border-amber-200 bg-amber-50/80 text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-300"
                  }`}
                >
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                  <span>{a.message}</span>
                </div>
              ))}
            </div>
          )}

          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="bg-[var(--surface-muted)]/60 border-b border-[var(--border)]">
                  <tr>
                    <th className="text-left px-4 py-3">Bill</th>
                    <th className="text-left px-4 py-3">Date / State</th>
                    <th className="text-right px-4 py-3">Subtotal</th>
                    <th className="text-right px-4 py-3">Tax (Eff. %)</th>
                    <th className="text-right px-4 py-3">Service / Fees</th>
                    <th className="text-right px-4 py-3">Grand Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)] font-mono tabular-nums">
                  {result.bills.map((b) => {
                    const feeSum = Object.values(b.fees).reduce((acc, v) => acc + Number(v || 0), 0);
                    return (
                      <tr key={b.id}>
                        <td className="px-4 py-3 font-sans font-semibold">{b.merchant_name || b.title}</td>
                        <td className="px-4 py-3 font-sans text-[var(--foreground-muted)]">{b.invoice_date || "—"} {b.transaction_state ? `· ${b.transaction_state}` : ""}</td>
                        <td className="px-4 py-3 text-right">{formatINR(b.subtotal)}</td>
                        <td className="px-4 py-3 text-right">{formatINR(b.tax_total)} {b.effective_tax_percent ? `(${b.effective_tax_percent}%)` : ""}</td>
                        <td className="px-4 py-3 text-right">{formatINR(feeSum)}</td>
                        <td className="px-4 py-3 text-right font-bold">{formatINR(b.grand_total)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>

          {result.item_comparisons.length > 0 && (
            <Card className="p-4 space-y-2">
              <h3 className="text-sm font-bold">Recurring Item Price Spread</h3>
              {result.item_comparisons.map((ic) => (
                <div key={ic.item_name} className="flex items-center justify-between text-xs border-b last:border-b-0 border-[var(--border)] py-2">
                  <span className="font-medium">{ic.item_name} ({ic.occurrences.length} bills)</span>
                  <Badge variant={Number(ic.unit_price_spread) > 0 ? "amber" : "emerald"}>
                    Spread: {formatINR(ic.unit_price_spread)}
                  </Badge>
                </div>
              ))}
            </Card>
          )}

          <p className="text-xs text-[var(--foreground-muted)]">{result.notes.join(" ")}</p>
        </div>
      )}
    </div>
  );
}
