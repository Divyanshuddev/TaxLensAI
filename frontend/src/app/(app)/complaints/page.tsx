"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Copy, Download, ExternalLink, MessageSquareWarning, Plus, Save } from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import type { BillSummary, Complaint } from "@/lib/types";
import { formatINR } from "@/lib/format";
import { Badge, Button, Card, EmptyState, Input, Label, Select, Textarea } from "@/components/ui/primitives";

const DESTINATIONS = [
  ["merchant", "Merchant Customer Support"],
  ["nch", "National Consumer Helpline (NCH 1915)"],
  ["consumer_commission", "Consumer Commission (e-Daakhil)"],
  ["gst_grievance", "GST Self-Service Grievance Portal"],
  ["electricity_provider", "Electricity Provider"],
  ["telecom_provider", "Telecom Provider"],
  ["ecommerce_marketplace", "E-Commerce Marketplace"],
  ["state_department", "State Consumer / Legal Metrology Dept."],
] as const;

export default function ComplaintsPage() {
  const qc = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [form, setForm] = useState({
    bill_id: "",
    destination: "merchant",
    consumer_name: "",
    consumer_email: "",
    consumer_phone: "",
    merchant_name: "",
    custom_disputed_amount: "",
    additional_notes: "",
  });
  const [editSubject, setEditSubject] = useState("");
  const [editBody, setEditBody] = useState("");
  const [editStatus, setEditStatus] = useState("draft");
  const [refNo, setRefNo] = useState("");

  const { data: complaints = [] } = useQuery<Complaint[]>({
    queryKey: ["complaints"],
    queryFn: () => apiFetch("/complaints"),
  });

  const { data: bills = [] } = useQuery<BillSummary[]>({
    queryKey: ["bills", "for-complaints"],
    queryFn: () => apiFetch("/bills?limit=50"),
  });

  const active = complaints.find((c) => c.id === selectedId) || complaints[0] || null;

  const selectComplaint = (c: Complaint) => {
    setSelectedId(c.id);
    setEditSubject(c.subject);
    setEditBody(c.body_text);
    setEditStatus(c.status);
    setRefNo(c.reference_number || "");
  };

  const genMut = useMutation({
    mutationFn: () =>
      apiFetch<Complaint>("/complaints/generate", {
        method: "POST",
        body: JSON.stringify({
          bill_id: form.bill_id || null,
          destination: form.destination,
          consumer_name: form.consumer_name || null,
          consumer_email: form.consumer_email || null,
          consumer_phone: form.consumer_phone || null,
          merchant_name: form.merchant_name || null,
          custom_disputed_amount: form.custom_disputed_amount ? Number(form.custom_disputed_amount) : null,
          additional_notes: form.additional_notes || null,
        }),
      }),
    onSuccess: (created) => {
      qc.invalidateQueries({ queryKey: ["complaints"] });
      selectComplaint(created);
      setCreating(false);
      toast.success("Draft complaint generated (never auto-submitted).");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const saveMut = useMutation({
    mutationFn: () =>
      apiFetch<Complaint>(`/complaints/${active!.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          subject: editSubject || active!.subject,
          body_text: editBody || active!.body_text,
          status: editStatus,
          reference_number: refNo || null,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["complaints"] });
      toast.success("Complaint updated.");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Consumer Complaint Generator</h1>
          <p className="text-sm text-[var(--foreground-muted)]">
            Draft, edit, export, and track consumer grievance letters. TaxLens AI never auto-submits complaints without your approval.
          </p>
        </div>
        <Button variant="emerald" onClick={() => setCreating((v) => !v)}>
          <Plus className="h-4 w-4" /> New Draft
        </Button>
      </div>

      {creating && (
        <Card className="p-6 space-y-4">
          <h2 className="text-base font-bold">Generate Complaint Draft</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <Label>Attach Audited Bill (Optional)</Label>
              <Select value={form.bill_id} onChange={(e) => setForm({ ...form, bill_id: e.target.value })}>
                <option value="">Manual complaint…</option>
                {bills.map((b) => <option key={b.id} value={b.id}>{b.merchant_name || b.title}</option>)}
              </Select>
            </div>
            <div>
              <Label>Destination Authority</Label>
              <Select value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })}>
                {DESTINATIONS.map(([k, lbl]) => <option key={k} value={k}>{lbl}</option>)}
              </Select>
            </div>
            <div><Label>Disputed Amount (₹)</Label><Input type="number" step="0.01" value={form.custom_disputed_amount} onChange={(e) => setForm({ ...form, custom_disputed_amount: e.target.value })} /></div>
            <div><Label>Your Name</Label><Input value={form.consumer_name} onChange={(e) => setForm({ ...form, consumer_name: e.target.value })} /></div>
            <div><Label>Your Email</Label><Input value={form.consumer_email} onChange={(e) => setForm({ ...form, consumer_email: e.target.value })} /></div>
            <div><Label>Merchant Name (if no bill)</Label><Input value={form.merchant_name} onChange={(e) => setForm({ ...form, merchant_name: e.target.value })} /></div>
          </div>
          <div><Label>Additional Notes</Label><Textarea rows={2} value={form.additional_notes} onChange={(e) => setForm({ ...form, additional_notes: e.target.value })} /></div>
          <Button variant="emerald" onClick={() => genMut.mutate()} disabled={genMut.isPending}>
            {genMut.isPending ? "Generating…" : "Generate Draft"}
          </Button>
        </Card>
      )}

      {complaints.length === 0 ? (
        <EmptyState
          icon={<MessageSquareWarning className="h-6 w-6" />}
          title="No complaint drafts yet"
          description="Generate a draft from an analyzed bill or click New Draft above."
        />
      ) : (
        <div className="grid lg:grid-cols-12 gap-5 items-start">
          <div className="lg:col-span-4 space-y-2.5">
            {complaints.map((c) => (
              <Card
                key={c.id}
                onClick={() => selectComplaint(c)}
                className={`p-4 cursor-pointer hover:ring-1 hover:ring-emerald-500 ${active?.id === c.id ? "ring-2 ring-emerald-600" : ""}`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <Badge variant="navy" className="capitalize">{c.status.replace("_", " ")}</Badge>
                  <span className="font-mono text-xs font-bold">{formatINR(c.disputed_amount)}</span>
                </div>
                <p className="text-xs font-semibold line-clamp-2">{c.subject}</p>
                <p className="text-[11px] text-[var(--foreground-muted)] mt-1 capitalize">{c.destination.replace("_", " ")}</p>
              </Card>
            ))}
          </div>

          {active && (
            <Card className="lg:col-span-8 p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      navigator.clipboard.writeText(`${editSubject || active.subject}\n\n${editBody || active.body_text}`);
                      toast.success("Copied complaint text.");
                    }}
                  >
                    <Copy className="h-3.5 w-3.5" /> Copy
                  </Button>
                  <a href={`${API_BASE}/complaints/${active.id}/export?fmt=pdf`}><Button variant="outline" size="sm"><Download className="h-3.5 w-3.5" /> PDF</Button></a>
                  <a href={`${API_BASE}/complaints/${active.id}/export?fmt=docx`}><Button variant="outline" size="sm"><Download className="h-3.5 w-3.5" /> DOCX</Button></a>
                  <a href={`${API_BASE}/complaints/${active.id}/export?fmt=bundle`}><Button variant="outline" size="sm"><Download className="h-3.5 w-3.5" /> Evidence ZIP</Button></a>
                </div>
                {active.official_portal_url && (
                  <a href={active.official_portal_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">
                    Open Official Portal <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>

              <div>
                <Label>Subject</Label>
                <Input value={selectedId === active.id ? editSubject : active.subject} onChange={(e) => { setSelectedId(active.id); setEditSubject(e.target.value); }} />
              </div>
              <div>
                <Label>Editable Draft Body</Label>
                <Textarea rows={12} className="font-mono text-xs leading-relaxed" value={selectedId === active.id ? editBody : active.body_text} onChange={(e) => { setSelectedId(active.id); setEditBody(e.target.value); }} />
              </div>
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <Label>Tracking Status (Manual)</Label>
                  <Select value={selectedId === active.id ? editStatus : active.status} onChange={(e) => { setSelectedId(active.id); setEditStatus(e.target.value); }}>
                    <option value="draft">Draft</option>
                    <option value="ready">Ready to Submit</option>
                    <option value="submitted_manually">Submitted Manually</option>
                    <option value="acknowledged">Acknowledged</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </Select>
                </div>
                <div>
                  <Label>Grievance Reference #</Label>
                  <Input value={selectedId === active.id ? refNo : (active.reference_number || "")} onChange={(e) => { setSelectedId(active.id); setRefNo(e.target.value); }} placeholder="e.g. NCH docket number" />
                </div>
              </div>
              <Button variant="emerald" onClick={() => saveMut.mutate()} disabled={saveMut.isPending}>
                <Save className="h-4 w-4" /> Save Changes
              </Button>
              {active.checklist_json && (
                <div className="pt-3 border-t border-[var(--border)]">
                  <h3 className="text-xs font-bold mb-2">Supporting Document Checklist</h3>
                  <ul className="space-y-1 text-xs text-[var(--foreground-muted)]">
                    {active.checklist_json.map((item) => <li key={item}>☐ {item}</li>)}
                  </ul>
                </div>
              )}
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
