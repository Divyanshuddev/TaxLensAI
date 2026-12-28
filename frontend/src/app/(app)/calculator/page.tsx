"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Plus, Trash2, Calculator, Download, Info } from "lucide-react";
import { toast } from "sonner";
import { apiFetch } from "@/lib/api";
import { formatINR } from "@/lib/format";
import { Badge, Button, Card, Input, Label, Select } from "@/components/ui/primitives";

interface CalcRow {
  id: string;
  name: string;
  quantity: string;
  unit_price: string;
  discount_amount: string;
  gst_rate_percent: string;
  cess_rate_percent: string;
  is_tax_inclusive: boolean;
  rate_source: "manual" | "government_rule";
  rule_code?: string;
}

interface CalcResponse {
  subtotal_taxable: string;
  discount_total: string;
  cgst_total: string;
  sgst_total: string;
  utgst_total: string;
  igst_total: string;
  cess_total: string;
  total_tax: string;
  unrounded_total: string;
  rounding_adjustment: string;
  grand_total: string;
  has_manual_rates: boolean;
  items: Array<{
    name: string;
    taxable_value: string;
    cgst_amount: string;
    sgst_amount: string;
    utgst_amount: string;
    igst_amount: string;
    cess_amount: string;
    total_tax: string;
    line_total: string;
    rate_source: string;
  }>;
}

interface VerifiedRate {
  code: string;
  title: string;
  category: string;
  tax_rate_percent: number | null;
  cess_rate_percent: number;
}

export default function CalculatorPage() {
  const [rows, setRows] = useState<CalcRow[]>([
    { id: "r1", name: "Item 1", quantity: "1", unit_price: "1000", discount_amount: "0", gst_rate_percent: "18", cess_rate_percent: "0", is_tax_inclusive: false, rate_source: "manual" },
  ]);
  const [isInterState, setIsInterState] = useState(false);
  const [isUT, setIsUT] = useState(false);
  const [roundTotal, setRoundTotal] = useState(true);
  const [result, setResult] = useState<CalcResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const { data: verifiedRates = [] } = useQuery<VerifiedRate[]>({
    queryKey: ["verified-rates"],
    queryFn: () => apiFetch("/tax/rates"),
  });

  const addRow = () => {
    setRows((prev) => [
      ...prev,
      { id: `r-${Date.now()}`, name: `Item ${prev.length + 1}`, quantity: "1", unit_price: "0", discount_amount: "0", gst_rate_percent: "5", cess_rate_percent: "0", is_tax_inclusive: false, rate_source: "manual" },
    ]);
  };

  const updateRow = (id: string, patch: Partial<CalcRow>) => {
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  };

  const handleCalculate = async () => {
    setLoading(true);
    try {
      const resp = await apiFetch<CalcResponse>("/tax/calculate", {
        method: "POST",
        body: JSON.stringify({
          is_inter_state: isInterState,
          is_union_territory: !isInterState && isUT,
          round_total: roundTotal,
          items: rows.map((r) => ({
            name: r.name || "Item",
            quantity: Number(r.quantity || 1),
            unit_price: Number(r.unit_price || 0),
            discount_amount: Number(r.discount_amount || 0),
            gst_rate_percent: Number(r.gst_rate_percent || 0),
            cess_rate_percent: Number(r.cess_rate_percent || 0),
            is_tax_inclusive: r.is_tax_inclusive,
            rate_source: r.rate_source,
            rule_code: r.rule_code,
          })),
        }),
      });
      setResult(resp);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Calculation failed.");
    } finally {
      setLoading(false);
    }
  };

  const exportCsv = () => {
    if (!result) return;
    const lines = ["Item,Taxable Value,CGST,SGST,UTGST,IGST,Cess,Total Tax,Line Total,Rate Source"];
    for (const it of result.items) {
      lines.push(`"${it.name}",${it.taxable_value},${it.cgst_amount},${it.sgst_amount},${it.utgst_amount},${it.igst_amount},${it.cess_amount},${it.total_tax},${it.line_total},${it.rate_source}`);
    }
    const blob = new Blob([lines.join("\n")], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "taxlens-gst-calculation.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Standalone GST Calculator</h1>
          <p className="text-sm text-[var(--foreground-muted)]">
            Deterministic Python Decimal arithmetic — tax-inclusive or exclusive, multi-item, discounts, cess, and rounding.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={addRow}><Plus className="h-4 w-4" />Add Line</Button>
          {result && <Button variant="outline" size="sm" onClick={exportCsv}><Download className="h-4 w-4" />Export CSV</Button>}
        </div>
      </div>

      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap gap-6 text-xs font-medium">
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={isInterState} onChange={(e) => setIsInterState(e.target.checked)} />
            Inter-state supply (IGST instead of CGST+SGST)
          </label>
          {!isInterState && (
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={isUT} onChange={(e) => setIsUT(e.target.checked)} />
              Union Territory without legislature (CGST + UTGST)
            </label>
          )}
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={roundTotal} onChange={(e) => setRoundTotal(e.target.checked)} />
            Round grand total to nearest ₹1 (ROUND_HALF_UP)
          </label>
        </div>

        <div className="space-y-3">
          {rows.map((r) => (
            <div key={r.id} className="rounded-xl border border-[var(--border)] p-4 grid sm:grid-cols-12 gap-3 items-end">
              <div className="sm:col-span-3">
                <Label>Item / Service</Label>
                <Input value={r.name} onChange={(e) => updateRow(r.id, { name: e.target.value })} />
              </div>
              <div className="sm:col-span-1">
                <Label>Qty</Label>
                <Input type="number" step="0.01" min="0.01" value={r.quantity} onChange={(e) => updateRow(r.id, { quantity: e.target.value })} />
              </div>
              <div className="sm:col-span-2">
                <Label>Unit Price (₹)</Label>
                <Input type="number" step="0.01" min="0" value={r.unit_price} onChange={(e) => updateRow(r.id, { unit_price: e.target.value })} />
              </div>
              <div className="sm:col-span-1">
                <Label>Disc (₹)</Label>
                <Input type="number" step="0.01" min="0" value={r.discount_amount} onChange={(e) => updateRow(r.id, { discount_amount: e.target.value })} />
              </div>
              <div className="sm:col-span-3">
                <div className="flex items-center justify-between mb-1.5">
                  <Label className="mb-0">GST % / Verified Rule</Label>
                  <Badge variant={r.rate_source === "government_rule" ? "emerald" : "amber"}>
                    {r.rate_source === "government_rule" ? "Official Rule" : "Manual Rate"}
                  </Badge>
                </div>
                <div className="flex gap-1.5">
                  <Input
                    type="number"
                    step="0.01"
                    className="w-20 font-mono"
                    value={r.gst_rate_percent}
                    onChange={(e) => updateRow(r.id, { gst_rate_percent: e.target.value, rate_source: "manual", rule_code: undefined })}
                  />
                  <Select
                    value={r.rule_code || ""}
                    onChange={(e) => {
                      const code = e.target.value;
                      const match = verifiedRates.find((v) => v.code === code);
                      if (match && match.tax_rate_percent != null) {
                        updateRow(r.id, {
                          gst_rate_percent: String(match.tax_rate_percent),
                          cess_rate_percent: String(match.cess_rate_percent || 0),
                          rate_source: "government_rule",
                          rule_code: match.code,
                        });
                      } else {
                        updateRow(r.id, { rate_source: "manual", rule_code: undefined });
                      }
                    }}
                  >
                    <option value="">Custom rate…</option>
                    {verifiedRates.map((vr) => (
                      <option key={vr.code} value={vr.code}>
                        {vr.tax_rate_percent}% — {vr.title.slice(0, 32)}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              <div className="sm:col-span-1">
                <Label>Cess %</Label>
                <Input type="number" step="0.01" min="0" value={r.cess_rate_percent} onChange={(e) => updateRow(r.id, { cess_rate_percent: e.target.value })} />
              </div>
              <div className="sm:col-span-1 flex items-center justify-between gap-1 pb-2">
                <label className="text-[11px] flex items-center gap-1 cursor-pointer" title="Price includes GST">
                  <input type="checkbox" checked={r.is_tax_inclusive} onChange={(e) => updateRow(r.id, { is_tax_inclusive: e.target.checked })} />
                  Incl.
                </label>
                {rows.length > 1 && (
                  <button onClick={() => setRows((prev) => prev.filter((x) => x.id !== r.id))} className="text-red-600 cursor-pointer" aria-label="Remove item">
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        <Button variant="emerald" onClick={handleCalculate} disabled={loading}>
          <Calculator className="h-4 w-4" />
          {loading ? "Calculating…" : "Calculate Exact GST"}
        </Button>
      </Card>

      {result && (
        <div className="space-y-4">
          {result.has_manual_rates && (
            <div className="flex items-center gap-2 rounded-lg border border-amber-200 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/30 p-3 text-xs text-amber-900 dark:text-amber-300">
              <Info className="h-4 w-4 shrink-0" />
              One or more rows use a manually entered tax rate. Select an officially sourced rule to verify applicability.
            </div>
          )}
          <div className="grid sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              ["Taxable Value", formatINR(result.subtotal_taxable)],
              ["CGST", formatINR(result.cgst_total)],
              ["SGST / UTGST", formatINR(Number(result.sgst_total) + Number(result.utgst_total))],
              ["IGST", formatINR(result.igst_total)],
              ["Cess", formatINR(result.cess_total)],
              ["Grand Total", formatINR(result.grand_total)],
            ].map(([label, val], idx) => (
              <Card key={label} className={`p-4 ${idx === 5 ? "bg-[#0B1F3A] text-white border-none" : ""}`}>
                <p className={`text-xs ${idx === 5 ? "text-slate-300" : "text-[var(--foreground-muted)]"}`}>{label}</p>
                <p className="mt-1 text-lg font-bold font-mono tabular-nums">{val}</p>
              </Card>
            ))}
          </div>
          <Card className="p-4 text-xs text-[var(--foreground-muted)] font-mono flex flex-wrap gap-6 tabular-nums">
            <span>Discounts: {formatINR(result.discount_total)}</span>
            <span>Total Tax: {formatINR(result.total_tax)}</span>
            <span>Unrounded: {formatINR(result.unrounded_total)}</span>
            <span>Rounding Adj: {formatINR(result.rounding_adjustment)}</span>
          </Card>
        </div>
      )}
    </div>
  );
}
