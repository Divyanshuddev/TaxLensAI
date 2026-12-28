"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Building2, KeyRound, Plus, Trash2, Upload, Copy } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatINR } from "@/lib/format";
import { Badge, Button, Card, Input, Label } from "@/components/ui/primitives";

export default function BusinessPage() {
  const qc = useQueryClient();
  const [wsName, setWsName] = useState("");
  const [wsGstin, setWsGstin] = useState("");
  const [keyName, setKeyName] = useState("");
  const [selectedWs, setSelectedWs] = useState("");
  const [newlyCreatedKey, setNewlyCreatedKey] = useState<string | null>(null);

  const { data: workspaces = [] } = useQuery<Array<{ id: string; name: string; workspace_type: string; gstin?: string; role: string }>>({
    queryKey: ["workspaces"],
    queryFn: () => apiFetch("/business/workspaces"),
  });

  const { data: vendorsData } = useQuery<{
    vendors: Array<{ merchant_name: string; merchant_gstin?: string; bill_count: number; total_spend: number }>;
  }>({
    queryKey: ["vendors"],
    queryFn: () => apiFetch("/business/vendors"),
  });

  const { data: duplicates = [] } = useQuery<Array<{ id: string; title: string; merchant_name?: string; grand_total?: number }>>({
    queryKey: ["business-duplicates"],
    queryFn: () => apiFetch("/business/duplicates"),
  });

  const { data: apiKeys = [] } = useQuery<Array<{ id: string; name: string; key_prefix: string; created_at: string }>>({
    queryKey: ["api-keys"],
    queryFn: () => apiFetch("/business/api-keys"),
  });

  const wsMut = useMutation({
    mutationFn: () => apiFetch("/business/workspaces", { method: "POST", body: JSON.stringify({ name: wsName, gstin: wsGstin || null }) }),
    onSuccess: () => {
      setWsName("");
      setWsGstin("");
      qc.invalidateQueries({ queryKey: ["workspaces"] });
      toast.success("Business workspace created.");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const keyMut = useMutation({
    mutationFn: () =>
      apiFetch<{ api_key: string }>("/business/api-keys", {
        method: "POST",
        body: JSON.stringify({ name: keyName, workspace_id: selectedWs || workspaces[0]?.id }),
      }),
    onSuccess: (res) => {
      setKeyName("");
      setNewlyCreatedKey(res.api_key);
      qc.invalidateQueries({ queryKey: ["api-keys"] });
      toast.success("API key generated. Copy it now!");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const revokeMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/business/api-keys/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["api-keys"] });
      toast.success("API key revoked.");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Business &amp; Bulk Auditing</h1>
          <p className="text-sm text-[var(--foreground-muted)]">Manage workspaces, monitor vendor spending, detect duplicate invoices, and issue API keys.</p>
        </div>
        <Link href="/scan"><Button variant="emerald"><Upload className="h-4 w-4" />Bulk Upload Invoices</Button></Link>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-sm"><Building2 className="h-4 w-4 text-emerald-600" /> Workspaces</div>
          <div className="space-y-2">
            {workspaces.map((w) => (
              <div key={w.id} className="flex items-center justify-between rounded-lg border border-[var(--border)] p-3 text-xs">
                <div>
                  <p className="font-semibold">{w.name}</p>
                  <p className="text-[var(--foreground-muted)] font-mono">{w.gstin || "No GSTIN set"}</p>
                </div>
                <Badge variant="navy" className="capitalize">{w.role}</Badge>
              </div>
            ))}
          </div>
          <div className="pt-3 border-t border-[var(--border)] grid sm:grid-cols-3 gap-2 items-end">
            <div><Label>Name</Label><Input value={wsName} onChange={(e) => setWsName(e.target.value)} placeholder="Acme Pvt Ltd" /></div>
            <div><Label>GSTIN</Label><Input value={wsGstin} onChange={(e) => setWsGstin(e.target.value.toUpperCase())} placeholder="Optional" /></div>
            <Button variant="primary" size="md" onClick={() => wsMut.mutate()} disabled={!wsName.trim()}><Plus className="h-4 w-4" />Create</Button>
          </div>
        </Card>

        <Card className="p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-sm"><KeyRound className="h-4 w-4 text-emerald-600" /> API Access Keys</div>
          {newlyCreatedKey && (
            <div className="rounded-lg border border-amber-300 bg-amber-50 dark:bg-amber-950/40 p-3 text-xs break-all">
              <p className="font-bold text-amber-900 dark:text-amber-300">Copy this API key now — it will not be shown again:</p>
              <div className="mt-1 flex items-center gap-2">
                <code className="font-mono">{newlyCreatedKey}</code>
                <button onClick={() => { navigator.clipboard.writeText(newlyCreatedKey); toast.success("Copied!"); }} className="cursor-pointer"><Copy className="h-3.5 w-3.5" /></button>
              </div>
            </div>
          )}
          <div className="space-y-2">
            {apiKeys.length === 0 ? (
              <p className="text-xs text-[var(--foreground-muted)]">No active API keys.</p>
            ) : (
              apiKeys.map((k) => (
                <div key={k.id} className="flex items-center justify-between rounded-lg border border-[var(--border)] p-3 text-xs">
                  <div>
                    <p className="font-semibold">{k.name}</p>
                    <p className="font-mono text-[var(--foreground-muted)]">{k.key_prefix}••••••••</p>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => revokeMut.mutate(k.id)}><Trash2 className="h-4 w-4 text-red-600" /></Button>
                </div>
              ))
            )}
          </div>
          <div className="pt-3 border-t border-[var(--border)] flex gap-2 items-end">
            <div className="flex-1"><Label>Key Label</Label><Input value={keyName} onChange={(e) => setKeyName(e.target.value)} placeholder="ERP Sync" /></div>
            <Button variant="outline" onClick={() => { setSelectedWs(workspaces[0]?.id || ""); keyMut.mutate(); }} disabled={!keyName.trim() || workspaces.length === 0}>Generate</Button>
          </div>
        </Card>
      </div>

      <Card className="p-5 space-y-3">
        <h2 className="text-sm font-bold">Vendor Spend Summary</h2>
        {(vendorsData?.vendors || []).length === 0 ? (
          <p className="text-xs text-[var(--foreground-muted)]">No vendors tracked yet. Upload invoices to aggregate vendor totals.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="border-b border-[var(--border)] text-[var(--foreground-muted)]">
                <tr>
                  <th className="text-left py-2">Vendor</th>
                  <th className="text-left py-2">GSTIN</th>
                  <th className="text-right py-2">Invoices</th>
                  <th className="text-right py-2">Total Spend</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {vendorsData!.vendors.map((v) => (
                  <tr key={`${v.merchant_name}-${v.merchant_gstin}`}>
                    <td className="py-2.5 font-semibold">{v.merchant_name}</td>
                    <td className="py-2.5 font-mono">{v.merchant_gstin || "—"}</td>
                    <td className="py-2.5 text-right font-mono">{v.bill_count}</td>
                    <td className="py-2.5 text-right font-mono font-semibold">{formatINR(v.total_spend)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {duplicates.length > 0 && (
        <Card className="p-5 border-amber-200 dark:border-amber-900 space-y-2">
          <h2 className="text-sm font-bold text-amber-800 dark:text-amber-300">Duplicate Invoice Alerts ({duplicates.length})</h2>
          {duplicates.map((d) => (
            <Link key={d.id} href={`/bills/${d.id}`} className="block text-xs hover:underline">
              {d.merchant_name || d.title} — {formatINR(d.grand_total)}
            </Link>
          ))}
        </Card>
      )}
    </div>
  );
}
