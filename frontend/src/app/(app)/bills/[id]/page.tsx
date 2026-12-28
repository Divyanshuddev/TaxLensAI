"use client";

import React, { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  ArrowLeft,
  Download,
  RefreshCw,
  ExternalLink,
  MessageSquareWarning,
  Bot,
  Save,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  XCircle,
} from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import type { BillCategory, BillDetail } from "@/lib/types";
import { useI18n } from "@/lib/i18n";
import { coverageHint, formatINR, statusLabel, verdictHeadline } from "@/lib/format";
import { Badge, Button, Card, Input, Label, Select, Skeleton, statusBadgeVariant } from "@/components/ui/primitives";
import { DocumentViewer, type OverlayRegion } from "@/components/bills/document-viewer";

interface JobStreamEvent {
  job_id: string;
  status: string;
  stage_index?: number;
  total_stages?: number;
  stage?: string;
  progress_percent?: number;
  message?: string;
  error_message?: string | null;
}

const STAGE_LABELS: Record<string, string> = {
  queued: "Getting ready to check your bill…",
  uploading_document: "1. Opening your bill",
  enhancing_document: "2. Clearing up the scan",
  extracting_text: "3. Reading text from the bill",
  identifying_category: "4. Figuring out what kind of bill this is",
  extracting_financial_info: "5. Picking out prices, taxes, and fees",
  retrieving_regulations: "6. Looking up matching tax rules",
  calculating_taxes: "7. Double-checking the math",
  verifying_charges: "8. Checking for extra or duplicate charges",
  validating_evidence: "9. Confirming official rule references",
  generating_report: "10. Writing your easy-to-read summary",
  completed: "All done!",
  failed: "Couldn't finish checking",
  cancelled: "Cancelled",
};

export default function BillDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const qc = useQueryClient();
  const { lang } = useI18n();
  const [activeTab, setActiveTab] = useState<"findings" | "extraction" | "items" | "taxes">("findings");
  const [viewMode, setViewMode] = useState<"simple" | "detailed">("simple");
  const [activeOverlayId, setActiveOverlayId] = useState<string | null>(null);
  const [jobEvent, setJobEvent] = useState<JobStreamEvent | null>(null);
  const [editDraft, setEditDraft] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  const { data: bill, isLoading } = useQuery<BillDetail>({
    queryKey: ["bill", id],
    queryFn: () => apiFetch(`/bills/${id}`),
  });

  const { data: categories = [] } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  useEffect(() => {
    if (!bill) return;
    setEditDraft({
      merchant_name: bill.merchant_name || "",
      merchant_gstin: bill.merchant_gstin || "",
      invoice_number: bill.invoice_number || "",
      invoice_date: bill.invoice_date || "",
      category: bill.category || "unknown",
      transaction_state: bill.transaction_state || "",
      is_specified_premises: bill.is_specified_premises === true ? "true" : bill.is_specified_premises === false ? "false" : "",
      taxable_value: bill.taxable_value != null ? String(bill.taxable_value) : "",
      cgst_total: bill.cgst_total != null ? String(bill.cgst_total) : "",
      sgst_total: bill.sgst_total != null ? String(bill.sgst_total) : "",
      igst_total: bill.igst_total != null ? String(bill.igst_total) : "",
      service_charge: bill.service_charge != null ? String(bill.service_charge) : "",
      convenience_fee: bill.convenience_fee != null ? String(bill.convenience_fee) : "",
      packaging_charge: bill.packaging_charge != null ? String(bill.packaging_charge) : "",
      delivery_charge: bill.delivery_charge != null ? String(bill.delivery_charge) : "",
      grand_total: bill.grand_total != null ? String(bill.grand_total) : "",
    });
  }, [bill]);

  // Connect genuine SSE stream when job is queued or running
  useEffect(() => {
    if (!bill?.latest_job_id) return;
    if (bill.status !== "processing" && bill.status !== "uploaded") return;
    const es = new EventSource(`${API_BASE}/jobs/${bill.latest_job_id}/stream`, { withCredentials: true });
    es.onmessage = (evt) => {
      try {
        const data = JSON.parse(evt.data) as JobStreamEvent;
        setJobEvent(data);
        if (data.status === "completed") {
          es.close();
          qc.invalidateQueries({ queryKey: ["bill", id] });
          toast.success("Audit complete!");
        } else if (data.status === "failed" || data.status === "cancelled") {
          es.close();
          qc.invalidateQueries({ queryKey: ["bill", id] });
          if (data.error_message) toast.error(data.error_message);
        }
      } catch {
        // ignore keepalive
      }
    };
    es.onerror = () => {
      es.close();
      setTimeout(() => qc.invalidateQueries({ queryKey: ["bill", id] }), 1500);
    };
    return () => es.close();
  }, [bill?.latest_job_id, bill?.status, id, qc]);

  const overlays = useMemo<OverlayRegion[]>(() => {
    if (!bill) return [];
    const list: OverlayRegion[] = [];
    for (const f of bill.latest_audit?.findings || []) {
      if (f.bbox) {
        list.push({
          id: `finding-${f.id}`,
          label: f.title,
          pageNumber: f.page_number || 1,
          bbox: f.bbox,
          tone: f.status === "verified_correct" ? "emerald" : f.status.includes("error") || f.status.includes("violation") ? "red" : "amber",
        });
      }
    }
    for (const ef of bill.extracted_fields || []) {
      if (ef.bbox) {
        list.push({
          id: `field-${ef.id}`,
          label: `${ef.field_name}: ${ef.normalized_value || ""}`,
          pageNumber: ef.page_number || 1,
          bbox: ef.bbox,
          tone: ef.needs_confirmation ? "amber" : "navy",
        });
      }
    }
    return list;
  }, [bill]);

  const handleSaveAndReanalyze = async (reanalyze: boolean) => {
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        merchant_name: editDraft.merchant_name || null,
        merchant_gstin: editDraft.merchant_gstin || null,
        invoice_number: editDraft.invoice_number || null,
        invoice_date: editDraft.invoice_date || null,
        category: editDraft.category || "unknown",
        transaction_state: editDraft.transaction_state || null,
        is_specified_premises:
          editDraft.is_specified_premises === "true"
            ? true
            : editDraft.is_specified_premises === "false"
            ? false
            : null,
      };
      for (const k of ["taxable_value", "cgst_total", "sgst_total", "igst_total", "service_charge", "convenience_fee", "packaging_charge", "delivery_charge", "grand_total"]) {
        payload[k] = editDraft[k] === "" ? null : Number(editDraft[k]);
      }
      await apiFetch(`/bills/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
      if (reanalyze) {
        const job = await apiFetch<{ id: string }>(`/bills/${id}/reanalyze`, { method: "POST", body: JSON.stringify({ allow_external_ai: bill?.allow_external_ai ?? false }) });
        setJobEvent({ job_id: job.id, status: "running", progress_percent: 5, stage: "queued" });
        toast.info("Saved changes & started re-analysis.");
      } else {
        toast.success("Changes saved.");
      }
      qc.invalidateQueries({ queryKey: ["bill", id] });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save changes.");
    } finally {
      setSaving(false);
    }
  };

  const handleCancelJob = async () => {
    if (!bill?.latest_job_id) return;
    await apiFetch(`/jobs/${bill.latest_job_id}/cancel`, { method: "POST" });
    qc.invalidateQueries({ queryKey: ["bill", id] });
    toast.info("Analysis job cancelled.");
  };

  const handleGenerateComplaint = async () => {
    try {
      const comp = await apiFetch<{ id: string }>("/complaints/generate", {
        method: "POST",
        body: JSON.stringify({ bill_id: id, destination: "merchant" }),
      });
      toast.success("Complaint draft created for review.");
      router.push(`/complaints?id=${comp.id}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not create complaint.");
    }
  };

  if (isLoading) return <div className="space-y-4"><Skeleton className="h-12" /><Skeleton className="h-[600px]" /></div>;
  if (!bill) return <Card className="p-8 text-center">Bill not found.</Card>;

  const doc = bill.documents[0];
  const audit = bill.latest_audit;
  const isProcessing = bill.status === "processing" || (jobEvent && ["queued", "running"].includes(jobEvent.status));

  return (
    <div className="space-y-5">
      {/* Header Bar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <Link href="/bills" className="mt-1 rounded-lg p-1.5 text-[var(--foreground-muted)] hover:bg-[var(--surface-muted)]">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight">{bill.merchant_name || bill.title}</h1>
              <Badge variant={statusBadgeVariant(audit?.compliance_assessment || bill.status)}>
                {statusLabel(audit?.compliance_assessment || bill.status)}
              </Badge>
              {bill.duplicate_of_bill_id && <Badge variant="amber">Possible Duplicate</Badge>}
            </div>
            <p className="text-xs text-[var(--foreground-muted)] mt-0.5">
              {bill.invoice_number ? `Bill #${bill.invoice_number} · ` : ""}
              {bill.invoice_date || "Date not found"} · Type: <span className="capitalize font-medium">{bill.category.replace("_", " ")}</span>
              {audit ? ` · Checked using: ${audit.ai_mode === "langgraph_ai" ? "Tax rules + AI" : "Official tax rules"}` : ""}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => handleSaveAndReanalyze(true)} disabled={saving}>
            <RefreshCw className="h-3.5 w-3.5" /> Re-check Bill
          </Button>
          <Button variant="outline" size="sm" onClick={handleGenerateComplaint}>
            <MessageSquareWarning className="h-3.5 w-3.5" /> Write Complaint
          </Button>
          <Link href={`/assistant?bill_id=${bill.id}`}>
            <Button variant="outline" size="sm"><Bot className="h-3.5 w-3.5" /> Ask a Question</Button>
          </Link>
          <div className="relative group">
            <Button variant="primary" size="sm"><Download className="h-3.5 w-3.5" /> Download Report</Button>
            <div className="hidden group-hover:flex flex-col absolute right-0 mt-1 w-36 rounded-lg border border-[var(--border)] bg-[var(--surface)] shadow-lg p-1 z-30">
              {(["pdf", "docx", "xlsx", "csv", "json"] as const).map((fmt) => (
                <a
                  key={fmt}
                  href={`${API_BASE}/bills/${bill.id}/report?fmt=${fmt}`}
                  className="rounded-md px-3 py-1.5 text-xs font-medium hover:bg-[var(--surface-muted)] uppercase"
                >
                  Download {fmt}
                </a>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Live SSE Progress Banner */}
      {isProcessing && (
        <Card className="p-4 border-emerald-300 dark:border-emerald-800 bg-emerald-50/50 dark:bg-emerald-950/20">
          <div className="flex items-center justify-between gap-4 mb-2">
            <div>
              <p className="text-sm font-semibold">
                {STAGE_LABELS[jobEvent?.stage || "processing"] || "Processing bill…"}
              </p>
              <p className="text-xs text-[var(--foreground-muted)]">{jobEvent?.message || "Streaming real-time stage updates via SSE"}</p>
            </div>
            <div className="flex items-center gap-3">
              <span className="font-mono text-sm font-bold">{jobEvent?.progress_percent ?? 10}%</span>
              <Button variant="outline" size="sm" onClick={handleCancelJob}>
                <XCircle className="h-3.5 w-3.5" /> Cancel
              </Button>
            </div>
          </div>
          <div className="h-2 w-full rounded-full bg-white/80 dark:bg-slate-800 overflow-hidden">
            <div className="h-full bg-emerald-600 transition-all duration-300" style={{ width: `${jobEvent?.progress_percent ?? 10}%` }} />
          </div>
        </Card>
      )}

      {/* OCR Warning Banner */}
      {doc?.preprocessing_metadata?.warnings?.length ? (
        <div className="rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/30 p-3 text-xs text-amber-900 dark:text-amber-300">
          <strong>Heads up about reading this file:</strong> {doc.preprocessing_metadata.warnings.join(" ")}
        </div>
      ) : null}

      {/* Plain-English Verdict Banner & Simple KPIs */}
      {(() => {
        const confirmedNum = Number(audit?.confirmed_discrepancy || 0);
        const potentialNum = Number(audit?.potential_discrepancy || 0);
        const totalToCheck = confirmedNum + potentialNum;
        const covNum = Number(audit?.evidence_coverage_percent ?? 0);
        const hasIssue = confirmedNum > 0 || potentialNum > 0;
        return (
          <Card
            className={`p-5 space-y-4 ${
              confirmedNum > 0
                ? "border-red-200 dark:border-red-900 bg-red-50/40 dark:bg-red-950/15"
                : potentialNum > 0
                ? "border-amber-200 dark:border-amber-900 bg-amber-50/40 dark:bg-amber-950/15"
                : "border-emerald-200 dark:border-emerald-900 bg-emerald-50/40 dark:bg-emerald-950/15"
            }`}
          >
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="space-y-1">
                <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--foreground-muted)]">
                  Bill Check Summary — In Plain English
                </p>
                <h2 className="text-lg font-bold leading-snug">
                  {audit ? verdictHeadline(audit.compliance_assessment, confirmedNum, potentialNum) : "Upload ready — check the bill details below."}
                </h2>
                <p className="text-xs text-[var(--foreground-muted)]">
                  {coverageHint(covNum)}
                </p>
              </div>
              <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--surface)] p-0.5 shrink-0 self-start">
                <button
                  type="button"
                  onClick={() => setViewMode("simple")}
                  className={`px-3 py-1 text-xs font-semibold rounded-md cursor-pointer transition-colors ${
                    viewMode === "simple"
                      ? "bg-[#0B1F3A] text-white dark:bg-emerald-600"
                      : "text-[var(--foreground-muted)] hover:text-[var(--foreground)]"
                  }`}
                >
                  Simple View
                </button>
                <button
                  type="button"
                  onClick={() => setViewMode("detailed")}
                  className={`px-3 py-1 text-xs font-semibold rounded-md cursor-pointer transition-colors ${
                    viewMode === "detailed"
                      ? "bg-[#0B1F3A] text-white dark:bg-emerald-600"
                      : "text-[var(--foreground-muted)] hover:text-[var(--foreground)]"
                  }`}
                >
                  Detailed / Legal
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3.5">
                <p className="text-[11px] font-semibold text-[var(--foreground-muted)]">What you paid</p>
                <p className="mt-1 text-xl font-bold font-display tabular-nums">{formatINR(audit?.amount_paid ?? bill.grand_total)}</p>
                <p className="text-[10px] text-[var(--foreground-muted)]">Total shown on the bill</p>
              </div>
              <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3.5">
                <p className="text-[11px] font-semibold text-[var(--foreground-muted)]">Fair bill estimate</p>
                <p className="mt-1 text-xl font-bold font-display tabular-nums">{formatINR(audit?.expected_payable)}</p>
                <p className="text-[10px] text-[var(--foreground-muted)]">Based on items &amp; tax rules</p>
              </div>
              <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3.5">
                <p className="text-[11px] font-semibold text-[var(--foreground-muted)]">Money to double-check</p>
                <p
                  className={`mt-1 text-xl font-bold font-display tabular-nums ${
                    confirmedNum > 0
                      ? "text-red-700 dark:text-red-400"
                      : hasIssue
                      ? "text-amber-700 dark:text-amber-400"
                      : "text-emerald-700 dark:text-emerald-400"
                  }`}
                >
                  {totalToCheck > 0 ? formatINR(totalToCheck) : "₹0.00"}
                </p>
                <p className="text-[10px] text-[var(--foreground-muted)]">
                  {confirmedNum > 0 && potentialNum > 0
                    ? `${formatINR(confirmedNum)} error · ${formatINR(potentialNum)} to confirm`
                    : confirmedNum > 0
                    ? "Confirmed math/tax error"
                    : potentialNum > 0
                    ? "Depends on your confirmation"
                    : "No extra charges flagged"}
                </p>
              </div>
              <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3.5">
                <p className="text-[11px] font-semibold text-[var(--foreground-muted)]">How complete is this check?</p>
                <p className="mt-1 text-xl font-bold font-display tabular-nums text-[#F26444]">{covNum}%</p>
                <div className="mt-1.5 h-1.5 w-full rounded-full bg-[var(--surface-muted)] overflow-hidden">
                  <div className="h-full bg-emerald-600 rounded-full" style={{ width: `${Math.min(100, covNum)}%` }} />
                </div>
              </div>
            </div>
          </Card>
        );
      })()}

      {/* Split-Screen Analysis Workspace */}
      <div className="grid lg:grid-cols-12 gap-5 items-start">
        {/* Left: Original Document Viewer */}
        <div className="lg:col-span-6 lg:sticky lg:top-20">
          {doc ? (
            <DocumentViewer
              signedUrl={doc.signed_url}
              contentType={doc.content_type}
              filename={doc.original_filename}
              overlays={overlays}
              activeOverlayId={activeOverlayId}
              onSelectOverlay={setActiveOverlayId}
            />
          ) : (
            <Card className="p-10 text-center text-sm text-[var(--foreground-muted)]">No document attached.</Card>
          )}
        </div>

        {/* Right: Structured Findings, Extraction Editor, Items, Taxes */}
        <div className="lg:col-span-6 space-y-4">
          <div className="flex border-b border-[var(--border)] gap-1 overflow-x-auto">
            {(
              [
                ["findings", `What We Found (${audit?.findings.length ?? 0})`],
                ["extraction", "Fix Bill Details"],
                ["items", `Items Listed (${bill.items.length})`],
                ["taxes", "Tax & Extra Fees"],
              ] as const
            ).map(([k, lbl]) => (
              <button
                key={k}
                onClick={() => setActiveTab(k)}
                className={`px-3.5 py-2.5 text-xs font-semibold border-b-2 transition-colors whitespace-nowrap cursor-pointer ${
                  activeTab === k
                    ? "border-emerald-600 text-emerald-700 dark:text-emerald-400"
                    : "border-transparent text-[var(--foreground-muted)] hover:text-[var(--foreground)]"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>

          {activeTab === "findings" && (
            <div className="space-y-3">
              {audit?.summary_en && viewMode === "detailed" && (
                <Card className="p-4 bg-[var(--surface-muted)]/50">
                  <p className="text-xs font-bold uppercase tracking-wider text-[var(--foreground-muted)] mb-1">Technical Summary &amp; Limitations</p>
                  <p className="text-sm leading-relaxed">{audit.summary_en}</p>
                  {audit.limitations && audit.limitations.length > 0 && (
                    <ul className="mt-2 pt-2 border-t border-[var(--border)] text-[11px] text-[var(--foreground-muted)] space-y-1">
                      {audit.limitations.slice(0, 5).map((lim, i) => <li key={i}>• {lim}</li>)}
                    </ul>
                  )}
                </Card>
              )}

              {(audit?.findings || []).map((f) => {
                const Icon =
                  f.status === "verified_correct"
                    ? CheckCircle2
                    : f.status.includes("error") || f.status.includes("violation")
                    ? AlertTriangle
                    : HelpCircle;
                return (
                  <Card
                    key={f.id}
                    onClick={() => f.bbox && setActiveOverlayId(`finding-${f.id}`)}
                    className={`p-4 space-y-2.5 ${f.bbox ? "cursor-pointer hover:ring-1 hover:ring-emerald-500" : ""} ${
                      activeOverlayId === `finding-${f.id}` ? "ring-2 ring-emerald-600" : ""
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start gap-2">
                        <Icon
                          className={`h-4 w-4 shrink-0 mt-0.5 ${
                            f.status === "verified_correct"
                              ? "text-emerald-600"
                              : f.status.includes("error") || f.status.includes("violation")
                              ? "text-red-600"
                              : "text-amber-600"
                          }`}
                        />
                        <h3 className="text-sm font-semibold leading-snug">{f.title}</h3>
                      </div>
                      <Badge variant={statusBadgeVariant(f.status)}>{statusLabel(f.status)}</Badge>
                    </div>
                    <p className="text-xs leading-relaxed text-[var(--foreground-muted)]">
                      {lang === "hi" && f.explanation_hi ? f.explanation_hi : f.explanation_en}
                    </p>
                    {(f.actual_amount != null || f.expected_amount != null) && (
                      <div className="grid grid-cols-3 gap-2 text-xs font-mono bg-[var(--surface-muted)]/60 rounded-lg px-3 py-2 tabular-nums">
                        <div>
                          <span className="block font-sans text-[10px] text-[var(--foreground-muted)]">Bill charged</span>
                          <strong>{formatINR(f.actual_amount)}</strong>
                        </div>
                        <div>
                          <span className="block font-sans text-[10px] text-[var(--foreground-muted)]">Should be</span>
                          <strong>{formatINR(f.expected_amount)}</strong>
                        </div>
                        {f.discrepancy_amount != null && (
                          <div>
                            <span className="block font-sans text-[10px] text-[var(--foreground-muted)]">Difference</span>
                            <strong>{formatINR(f.discrepancy_amount)}</strong>
                          </div>
                        )}
                      </div>
                    )}
                    {f.recommended_action && (
                      <div className="rounded-lg border border-emerald-200/70 dark:border-emerald-900/60 bg-emerald-50/40 dark:bg-emerald-950/20 px-3 py-2 text-[11px] text-[var(--foreground)]">
                        <strong>What you can do:</strong> {f.recommended_action}
                      </div>
                    )}
                    {f.evidence && f.evidence.length > 0 && (
                      viewMode === "detailed" ? (
                        <div className="pt-2 border-t border-[var(--border)] space-y-1">
                          <p className="text-[10px] font-bold uppercase tracking-wider text-[var(--foreground-muted)]">Official Rule Sources</p>
                          {f.evidence.map((ev) => (
                            <div key={ev.id} className="flex items-center justify-between gap-2 text-[11px]">
                              <span className="text-[var(--foreground-muted)] truncate">
                                <strong>{ev.notification_number || ev.issuing_authority}</strong> — {ev.source_title}
                              </span>
                              {ev.official_url && (
                                <a href={ev.official_url} target="_blank" rel="noopener noreferrer" className="text-emerald-700 dark:text-emerald-400 inline-flex items-center gap-0.5 shrink-0 hover:underline">
                                  Source <ExternalLink className="h-3 w-3" />
                                </a>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <details className="pt-1.5 border-t border-[var(--border)] text-[11px]">
                          <summary className="cursor-pointer font-medium text-[var(--foreground-muted)] hover:text-[var(--foreground)]">
                            See official government rule behind this ({f.evidence.length})
                          </summary>
                          <div className="mt-2 space-y-1.5">
                            {f.evidence.map((ev) => (
                              <div key={ev.id} className="flex items-center justify-between gap-2">
                                <span className="text-[var(--foreground-muted)]">
                                  {ev.source_title} {ev.notification_number ? `(${ev.notification_number})` : ""}
                                </span>
                                {ev.official_url && (
                                  <a href={ev.official_url} target="_blank" rel="noopener noreferrer" className="text-emerald-700 dark:text-emerald-400 inline-flex items-center gap-0.5 shrink-0 hover:underline">
                                    Open <ExternalLink className="h-3 w-3" />
                                  </a>
                                )}
                              </div>
                            ))}
                          </div>
                        </details>
                      )
                    )}
                  </Card>
                );
              })}

              {bill.gstin_check && (
                <Card className="p-4">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-xs font-bold">
                      Seller&apos;s Tax ID (GSTIN): <span className="font-mono">{bill.gstin_check.gstin}</span>
                    </span>
                    <Badge variant={bill.gstin_check.checksum_valid ? "amber" : "red"}>
                      {bill.gstin_check.checksum_valid ? "Format Looks Valid" : "Invalid Number"}
                    </Badge>
                  </div>
                  <p className="text-xs text-[var(--foreground-muted)]">
                    {bill.gstin_check.checksum_valid
                      ? `This 15-character tax ID matches the official format for ${bill.gstin_check.state_name || "India"}. To be 100% sure the shop's registration is still active, check it on the GST website below.`
                      : bill.gstin_check.explanation}
                  </p>
                  <a href={bill.gstin_check.official_verification_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">
                    Check on official GST website <ExternalLink className="h-3 w-3" />
                  </a>
                </Card>
              )}
            </div>
          )}

          {activeTab === "extraction" && (
            <Card className="p-5 space-y-4">
              <p className="text-xs text-[var(--foreground-muted)]">
                Did we misread anything from your bill photo or PDF? Fix the numbers below and click <strong>Save &amp; Re-check</strong>.
              </p>
              <div className="grid sm:grid-cols-2 gap-3">
                <div><Label>Shop / Restaurant Name</Label><Input value={editDraft.merchant_name || ""} onChange={(e) => setEditDraft({ ...editDraft, merchant_name: e.target.value })} /></div>
                <div>
                  <Label>Seller&apos;s Tax ID (GSTIN)</Label>
                  <Input className="font-mono" value={editDraft.merchant_gstin || ""} onChange={(e) => setEditDraft({ ...editDraft, merchant_gstin: e.target.value.toUpperCase() })} />
                  <p className="text-[10px] text-[var(--foreground-muted)] mt-0.5">15-character number printed near the top of GST bills</p>
                </div>
                <div><Label>Bill / Invoice Number</Label><Input className="font-mono" value={editDraft.invoice_number || ""} onChange={(e) => setEditDraft({ ...editDraft, invoice_number: e.target.value })} /></div>
                <div><Label>Bill Date</Label><Input type="date" value={editDraft.invoice_date || ""} onChange={(e) => setEditDraft({ ...editDraft, invoice_date: e.target.value })} /></div>
                <div>
                  <Label>Type of Bill</Label>
                  <Select value={editDraft.category || "unknown"} onChange={(e) => setEditDraft({ ...editDraft, category: e.target.value })}>
                    <option value="unknown">Not sure</option>
                    {categories.map((c) => <option key={c.key} value={c.key}>{c.label_en}</option>)}
                  </Select>
                </div>
                <div>
                  <Label>Inside a Luxury Hotel?</Label>
                  <Select value={editDraft.is_specified_premises || ""} onChange={(e) => setEditDraft({ ...editDraft, is_specified_premises: e.target.value })}>
                    <option value="">Not sure</option>
                    <option value="false">No — normal restaurant (5% GST)</option>
                    <option value="true">Yes — hotel with rooms &gt; ₹7,500/night (18% GST)</option>
                  </Select>
                </div>
                <div>
                  <Label>Item Subtotal Before Tax (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.taxable_value || ""} onChange={(e) => setEditDraft({ ...editDraft, taxable_value: e.target.value })} />
                </div>
                <div>
                  <Label>CGST — Central Tax (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.cgst_total || ""} onChange={(e) => setEditDraft({ ...editDraft, cgst_total: e.target.value })} />
                </div>
                <div>
                  <Label>SGST — State Tax (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.sgst_total || ""} onChange={(e) => setEditDraft({ ...editDraft, sgst_total: e.target.value })} />
                </div>
                <div>
                  <Label>IGST — Inter-state Tax (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.igst_total || ""} onChange={(e) => setEditDraft({ ...editDraft, igst_total: e.target.value })} />
                </div>
                <div>
                  <Label>Service Charge / Optional Tip (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.service_charge || ""} onChange={(e) => setEditDraft({ ...editDraft, service_charge: e.target.value })} />
                </div>
                <div>
                  <Label>Final Total Paid (₹)</Label>
                  <Input type="number" step="0.01" value={editDraft.grand_total || ""} onChange={(e) => setEditDraft({ ...editDraft, grand_total: e.target.value })} />
                </div>
              </div>
              <div className="flex gap-2 pt-2">
                <Button variant="outline" onClick={() => handleSaveAndReanalyze(false)} disabled={saving}>
                  <Save className="h-4 w-4" /> Save Changes
                </Button>
                <Button variant="emerald" onClick={() => handleSaveAndReanalyze(true)} disabled={saving}>
                  <RefreshCw className="h-4 w-4" /> Save &amp; Re-check Bill
                </Button>
              </div>
            </Card>
          )}

          {activeTab === "items" && (
            <Card className="overflow-hidden">
              {bill.items.length === 0 ? (
                <p className="p-6 text-sm text-[var(--foreground-muted)] text-center">No individual items were read from this bill. The check above used your bill totals.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="bg-[var(--surface-muted)]/60 border-b border-[var(--border)]">
                      <tr>
                        <th className="text-left px-3 py-2.5">Item</th>
                        <th className="text-right px-3 py-2.5">Qty</th>
                        <th className="text-right px-3 py-2.5">Price Each</th>
                        {viewMode === "detailed" && <th className="text-left px-3 py-2.5">Tax Code (HSN/SAC)</th>}
                        <th className="text-right px-3 py-2.5">Total</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border)]">
                      {bill.items.map((it, idx) => (
                        <tr key={it.id || idx}>
                          <td className="px-3 py-2.5 font-medium">{it.name}</td>
                          <td className="px-3 py-2.5 text-right font-mono tabular-nums">{it.quantity}</td>
                          <td className="px-3 py-2.5 text-right font-mono tabular-nums">{formatINR(it.unit_price)}</td>
                          {viewMode === "detailed" && <td className="px-3 py-2.5 font-mono">{it.hsn_code || it.sac_code || "—"}</td>}
                          <td className="px-3 py-2.5 text-right font-mono font-semibold tabular-nums">{formatINR(it.line_total)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          )}

          {activeTab === "taxes" && (
            <Card className="p-5 space-y-4 text-sm">
              <div>
                <h3 className="font-bold">Where Your Money Went</h3>
                <p className="text-xs text-[var(--foreground-muted)]">A simple breakdown of taxes and extra fees charged on this bill.</p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
                  <p className="text-[var(--foreground-muted)]">CGST (Central Govt. tax)</p>
                  <p className="text-base font-bold font-mono tabular-nums mt-0.5">{formatINR(bill.cgst_total ?? 0)}</p>
                </div>
                <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
                  <p className="text-[var(--foreground-muted)]">SGST / UTGST (State Govt. tax)</p>
                  <p className="text-base font-bold font-mono tabular-nums mt-0.5">{formatINR(Number(bill.sgst_total || 0) + Number(bill.utgst_total || 0))}</p>
                </div>
                <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
                  <p className="text-[var(--foreground-muted)]">IGST (Other-state orders only)</p>
                  <p className="text-base font-bold font-mono tabular-nums mt-0.5">{formatINR(bill.igst_total ?? 0)}</p>
                </div>
                <div className="rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 p-3">
                  <p className="text-emerald-800 dark:text-emerald-300">Expected total tax (by rules)</p>
                  <p className="text-base font-bold font-mono tabular-nums text-emerald-700 dark:text-emerald-400 mt-0.5">
                    {audit?.expected_tax_total != null ? formatINR(audit.expected_tax_total) : "Needs item tax details"}
                  </p>
                </div>
              </div>
              <div className="pt-3 border-t border-[var(--border)] space-y-1.5 text-xs">
                <p className="font-semibold">Extra Fees on This Bill</p>
                <div className="grid grid-cols-2 gap-2 text-[var(--foreground-muted)]">
                  <span>Service Charge (optional tip): <strong className="text-[var(--foreground)] font-mono">{formatINR(bill.service_charge ?? 0)}</strong></span>
                  <span>Convenience / Platform Fee: <strong className="text-[var(--foreground)] font-mono">{formatINR(bill.convenience_fee ?? 0)}</strong></span>
                  <span>Packaging / Carry Bag: <strong className="text-[var(--foreground)] font-mono">{formatINR(bill.packaging_charge ?? 0)}</strong></span>
                  <span>Delivery Fee: <strong className="text-[var(--foreground)] font-mono">{formatINR(bill.delivery_charge ?? 0)}</strong></span>
                </div>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
