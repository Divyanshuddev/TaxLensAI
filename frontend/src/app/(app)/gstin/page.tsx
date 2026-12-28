"use client";

import React, { useState } from "react";
import { ShieldCheck, ExternalLink, AlertTriangle, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { apiFetch } from "@/lib/api";
import type { GstinResponse } from "@/lib/types";
import { previewValidateGstin } from "@/lib/gstin";
import { Badge, Button, Card, Input, Label } from "@/components/ui/primitives";

export default function GstinPage() {
  const [gstin, setGstin] = useState("");
  const [merchantName, setMerchantName] = useState("");
  const [result, setResult] = useState<GstinResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const preview = gstin.length >= 15 ? previewValidateGstin(gstin) : null;

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const resp = await apiFetch<GstinResponse>("/gstin/verify", {
        method: "POST",
        body: JSON.stringify({ gstin, merchant_name: merchantName || undefined }),
      });
      setResult(resp);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="text-center">
        <h1 className="text-2xl font-bold tracking-tight">GSTIN Verification</h1>
        <p className="text-sm text-[var(--foreground-muted)]">
          Validates 15-character format, state code, PAN structure, and official Mod-36 checksum. Never claims active registration without an authorized live registry check.
        </p>
      </div>

      <Card className="p-6">
        <form onSubmit={handleVerify} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="gstin-input">15-Character GSTIN</Label>
              <Input
                id="gstin-input"
                value={gstin}
                onChange={(e) => setGstin(e.target.value.toUpperCase().replace(/\s/g, ""))}
                placeholder="e.g. 27AAPFU0939F1ZV"
                className="font-mono uppercase tracking-wider"
                maxLength={15}
                required
              />
              {preview && (
                <p className={`mt-1 text-[11px] ${preview.checksumValid ? "text-emerald-700 dark:text-emerald-400" : "text-red-600"}`}>
                  Instant checksum preview: {preview.checksumValid ? "Matches Mod-36" : `Mismatch (expected '${preview.expected || "?"}')`}
                </p>
              )}
            </div>
            <div>
              <Label htmlFor="merchant-name">Merchant Name (Optional comparison)</Label>
              <Input
                id="merchant-name"
                value={merchantName}
                onChange={(e) => setMerchantName(e.target.value)}
                placeholder="Printed merchant name"
              />
            </div>
          </div>
          <Button type="submit" variant="emerald" disabled={loading || !gstin}>
            <ShieldCheck className="h-4 w-4" />
            {loading ? "Checking…" : "Validate & Check Registration"}
          </Button>
        </form>
      </Card>

      {result && (
        <Card className="p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              {result.checksum_valid ? (
                <CheckCircle2 className="h-5 w-5 text-amber-600" />
              ) : (
                <AlertTriangle className="h-5 w-5 text-red-600" />
              )}
              <span className="font-mono text-lg font-bold tracking-wider">{result.gstin}</span>
            </div>
            <Badge
              variant={
                result.verification_status === "registration_verified"
                  ? "emerald"
                  : result.verification_status === "invalid_gstin"
                  ? "red"
                  : "amber"
              }
            >
              {result.status_label}
            </Badge>
          </div>

          <p className="text-sm leading-relaxed text-[var(--foreground-muted)]">{result.explanation}</p>

          <div className="grid sm:grid-cols-3 gap-3 text-xs">
            <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
              <p className="text-[var(--foreground-muted)]">Format Valid</p>
              <p className="mt-1 font-bold">{result.format_valid ? "Yes" : "No"}</p>
            </div>
            <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
              <p className="text-[var(--foreground-muted)]">Mod-36 Checksum</p>
              <p className="mt-1 font-bold">
                {result.checksum_valid ? "Valid" : `Invalid (expected ${result.expected_checksum || "—"})`}
              </p>
            </div>
            <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
              <p className="text-[var(--foreground-muted)]">State / UT</p>
              <p className="mt-1 font-bold">{result.state_name ? `${result.state_name} (${result.state_code})` : "Unknown"}</p>
            </div>
            <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3">
              <p className="text-[var(--foreground-muted)]">PAN Extracted</p>
              <p className="mt-1 font-mono font-bold">{result.pan_extracted || "—"} ({result.pan_valid ? "Valid" : "Invalid"})</p>
            </div>
            <div className="rounded-lg bg-[var(--surface-muted)]/60 p-3 sm:col-span-2">
              <p className="text-[var(--foreground-muted)]">Entity Structure Hint (4th PAN char)</p>
              <p className="mt-1 font-bold">{result.entity_type_hint || "—"}</p>
            </div>
          </div>

          {result.errors.length > 0 && (
            <ul className="text-xs text-red-700 dark:text-red-400 space-y-1 list-disc list-inside">
              {result.errors.map((e) => <li key={e}>{e}</li>)}
            </ul>
          )}

          <div className="pt-2 border-t border-[var(--border)] flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="text-[var(--foreground-muted)]">
              TaxLens AI never bypasses the GST Portal CAPTCHA. Verify live registration directly:
            </span>
            <a
              href={result.official_verification_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 font-semibold text-emerald-700 dark:text-emerald-400 hover:underline"
            >
              Official GST Portal Search <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </Card>
      )}
    </div>
  );
}
