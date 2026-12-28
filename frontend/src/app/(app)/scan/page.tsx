"use client";

import React, { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { Upload, Camera, X, FileCheck2, ChevronDown } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BillCategory } from "@/lib/types";
import { INDIAN_STATES } from "@/lib/gstin";
import { Button, Card, Input, Label, Select } from "@/components/ui/primitives";

export default function ScanBillPage() {
  const router = useRouter();
  const [files, setFiles] = useState<File[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [showOptions, setShowOptions] = useState(false);
  const [category, setCategory] = useState("auto");
  const [state, setState] = useState("");
  const [invoiceDate, setInvoiceDate] = useState("");
  const [specifiedPremises, setSpecifiedPremises] = useState<"" | "true" | "false">("");
  const [allowExternalAi, setAllowExternalAi] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);

  const [cameraOpen, setCameraOpen] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const { data: categories = [] } = useQuery<BillCategory[]>({
    queryKey: ["categories"],
    queryFn: () => apiFetch("/categories"),
  });

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const valid: File[] = [];
    for (const f of Array.from(incoming)) {
      if (f.size > 20 * 1024 * 1024) {
        toast.error(`"${f.name}" is larger than 20 MB.`);
        continue;
      }
      valid.push(f);
    }
    setFiles((prev) => [...prev, ...valid]);
  };

  const openCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      }, 100);
    } catch {
      toast.error("Camera isn't available on this device.");
    }
  };

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraOpen(false);
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) return;
      setFiles((prev) => [...prev, new File([blob], `bill-${Date.now()}.jpg`, { type: "image/jpeg" })]);
      stopCamera();
    }, "image/jpeg", 0.92);
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setProgress(10);
    try {
      let lastBillId = "";
      const batchId = files.length > 1 ? `batch-${Date.now()}` : undefined;
      for (let i = 0; i < files.length; i++) {
        const f = files[i];
        const fd = new FormData();
        fd.append("file", f);
        fd.append("title", f.name.replace(/\.[^.]+$/, ""));
        if (category && category !== "auto") fd.append("category", category);
        if (state) fd.append("transaction_state", state);
        if (invoiceDate) fd.append("invoice_date_str", invoiceDate);
        if (specifiedPremises !== "") fd.append("is_specified_premises", specifiedPremises);
        fd.append("allow_external_ai", String(allowExternalAi));
        fd.append("auto_analyze", "true");
        if (batchId) fd.append("batch_id", batchId);

        const res = await apiFetch<{ bill: { id: string }; duplicate_detected?: boolean; warning?: string }>(
          "/bills/upload",
          { method: "POST", body: fd }
        );
        lastBillId = res.bill.id;
        if (res.duplicate_detected) toast.warning(`"${f.name}" looks like a duplicate bill.`);
        if (res.warning) toast.warning(res.warning);
        setProgress(Math.round(((i + 1) / files.length) * 100));
      }
      router.push(files.length === 1 ? `/bills/${lastBillId}` : "/bills");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl mx-auto">
      <div className="text-center">
        <h1 className="text-2xl font-bold tracking-tight">Scan a Bill</h1>
        <p className="text-sm text-[var(--foreground-muted)] mt-1">Drop a PDF or photo and we&apos;ll check it for you.</p>
      </div>

      <Card className="p-6 space-y-5">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            addFiles(e.dataTransfer.files);
          }}
          className={`rounded-xl border-2 border-dashed p-10 text-center transition-colors ${
            dragActive ? "border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/20" : "border-[var(--border)]"
          }`}
        >
          <Upload className="h-8 w-8 mx-auto text-emerald-600 mb-3" />
          <p className="text-sm font-semibold">Drag your bill here</p>
          <p className="mt-1 text-xs text-[var(--foreground-muted)]">PDF, JPG, PNG, WEBP, or HEIC (up to 20 MB)</p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <label className="inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl bg-[#1F1F1F] dark:bg-[#FFE07D] dark:text-[#1F1F1F] px-5 text-sm font-semibold text-white hover:opacity-90">
              Choose File
              <input
                type="file"
                multiple
                accept=".pdf,.jpg,.jpeg,.png,.webp,.heic,.heif"
                className="hidden"
                onChange={(e) => addFiles(e.target.files)}
              />
            </label>
            <Button type="button" variant="outline" onClick={openCamera}>
              <Camera className="h-4 w-4" />
              Camera
            </Button>
          </div>
        </div>

        {files.length > 0 && (
          <div className="space-y-2">
            {files.map((f, idx) => (
              <div key={`${f.name}-${idx}`} className="flex items-center justify-between rounded-lg border border-[var(--border)] px-3.5 py-2.5 text-sm">
                <div className="flex items-center gap-2 min-w-0">
                  <FileCheck2 className="h-4 w-4 text-emerald-600 shrink-0" />
                  <span className="truncate font-medium">{f.name}</span>
                </div>
                <button
                  onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                  className="text-[var(--foreground-muted)] hover:text-red-600 cursor-pointer"
                  aria-label="Remove file"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        <div>
          <button
            type="button"
            onClick={() => setShowOptions((v) => !v)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--foreground-muted)] hover:text-[var(--foreground)] cursor-pointer"
          >
            <ChevronDown className={`h-3.5 w-3.5 transition-transform ${showOptions ? "rotate-180" : ""}`} />
            Optional details
          </button>

          {showOptions && (
            <div className="mt-3 pt-3 border-t border-[var(--border)] space-y-4">
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <Label htmlFor="scan-cat">Type of bill</Label>
                  <Select id="scan-cat" value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="auto">Auto-detect</option>
                    {categories.map((c) => <option key={c.key} value={c.key}>{c.label_en}</option>)}
                  </Select>
                </div>
                <div>
                  <Label htmlFor="scan-state">State</Label>
                  <Select id="scan-state" value={state} onChange={(e) => setState(e.target.value)}>
                    <option value="">Optional</option>
                    {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
                  </Select>
                </div>
                <div>
                  <Label htmlFor="scan-date">Bill date</Label>
                  <Input id="scan-date" type="date" value={invoiceDate} onChange={(e) => setInvoiceDate(e.target.value)} />
                </div>
                <div>
                  <Label htmlFor="scan-prem">Inside a luxury hotel?</Label>
                  <Select id="scan-prem" value={specifiedPremises} onChange={(e) => setSpecifiedPremises(e.target.value as "" | "true" | "false")}>
                    <option value="">Not sure</option>
                    <option value="false">No (5% GST)</option>
                    <option value="true">Yes (18% GST)</option>
                  </Select>
                </div>
              </div>
              <label className="flex items-start gap-2 text-xs text-[var(--foreground-muted)] cursor-pointer">
                <input type="checkbox" checked={allowExternalAi} onChange={(e) => setAllowExternalAi(e.target.checked)} className="mt-0.5 rounded" />
                <span>Allow optional AI summary (off by default; math always uses exact tax rules).</span>
              </label>
            </div>
          )}
        </div>

        {uploading && (
          <div className="h-1.5 w-full rounded-full bg-[var(--surface-muted)] overflow-hidden">
            <div className="h-full bg-emerald-600 transition-all" style={{ width: `${progress}%` }} />
          </div>
        )}

        <Button variant="emerald" size="lg" className="w-full" onClick={handleUpload} disabled={uploading || files.length === 0}>
          {uploading ? `Uploading (${progress}%)…` : files.length > 1 ? `Check ${files.length} Bills` : "Check This Bill"}
        </Button>
      </Card>

      {cameraOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <Card className="w-full max-w-lg p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold">Take a photo of your bill</h2>
              <Button variant="ghost" size="sm" onClick={stopCamera}>Close</Button>
            </div>
            <video ref={videoRef} autoPlay playsInline className="w-full rounded-lg bg-black aspect-[4/3] object-cover" />
            <Button variant="emerald" className="w-full" onClick={capturePhoto}>Capture Photo</Button>
          </Card>
        </div>
      )}
    </div>
  );
}
