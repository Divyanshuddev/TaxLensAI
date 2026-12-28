"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Download, Save, Trash2, CreditCard } from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import type { User } from "@/lib/types";
import { INDIAN_STATES } from "@/lib/gstin";
import { Badge, Button, Card, Input, Label, Select } from "@/components/ui/primitives";

export default function SettingsPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const { setLang } = useI18n();
  const { setTheme } = useTheme();

  const { data: user } = useQuery<User>({ queryKey: ["me"], queryFn: () => apiFetch("/auth/me") });
  const { data: sub } = useQuery<{
    plan_code: string;
    status: string;
    monthly_bill_limit: number;
    bills_used_this_month: number;
    razorpay_configured: boolean;
    razorpay_mode: string;
  }>({ queryKey: ["subscription-me"], queryFn: () => apiFetch("/subscriptions/me") });

  const [form, setForm] = useState({
    full_name: "",
    phone: "",
    state: "",
    city: "",
    preferred_language: "en",
    theme: "light",
    gstin: "",
    organization_name: "",
    data_retention_days: "365",
    ai_consent_given: false,
  });

  useEffect(() => {
    if (!user) return;
    setForm({
      full_name: user.full_name || "",
      phone: user.profile?.phone || "",
      state: user.profile?.state || "",
      city: user.profile?.city || "",
      preferred_language: user.profile?.preferred_language || "en",
      theme: user.profile?.theme || "light",
      gstin: user.profile?.gstin || "",
      organization_name: user.profile?.organization_name || "",
      data_retention_days: String(user.profile?.data_retention_days || 365),
      ai_consent_given: user.ai_consent_given,
    });
  }, [user]);

  const handleSave = async () => {
    try {
      await apiFetch("/auth/me", {
        method: "PATCH",
        body: JSON.stringify({
          ...form,
          data_retention_days: Number(form.data_retention_days || 365),
        }),
      });
      setLang(form.preferred_language as "en" | "hi");
      if (form.theme === "light" || form.theme === "dark") setTheme(form.theme);
      qc.invalidateQueries({ queryKey: ["me"] });
      toast.success("Settings saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save settings.");
    }
  };

  const handleUpgrade = async (planCode: string) => {
    try {
      const order = await apiFetch<{ order_id: string }>("/subscriptions/checkout", {
        method: "POST",
        body: JSON.stringify({ plan_code: planCode }),
      });
      toast.info(`Razorpay order created: ${order.order_id}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Payment checkout unavailable.");
    }
  };

  const handleDeleteAccount = async () => {
    if (!confirm("Deactivate and delete your TaxLens AI account? This signs you out immediately.")) return;
    try {
      await apiFetch("/auth/me", { method: "DELETE" });
      qc.clear();
      toast.success("Account deleted.");
      router.push("/");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Account deletion failed.");
    }
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings &amp; Privacy</h1>
        <p className="text-sm text-[var(--foreground-muted)]">Manage your profile, AI consent, subscription, data exports, and account lifecycle.</p>
      </div>

      <Card className="p-6 space-y-4">
        <h2 className="text-base font-bold">Profile &amp; Preferences</h2>
        <div className="grid sm:grid-cols-2 gap-4">
          <div><Label>Full Name</Label><Input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
          <div><Label>Phone</Label><Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
          <div>
            <Label>State / UT</Label>
            <Select value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })}>
              <option value="">Select state…</option>
              {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
          </div>
          <div><Label>City</Label><Input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} /></div>
          <div>
            <Label>Preferred Language</Label>
            <Select value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}>
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
            </Select>
          </div>
          <div>
            <Label>Theme</Label>
            <Select value={form.theme} onChange={(e) => setForm({ ...form, theme: e.target.value })}>
              <option value="light">Light</option>
              <option value="dark">Dark</option>
              <option value="system">System</option>
            </Select>
          </div>
          <div><Label>Data Retention (days)</Label><Input type="number" min={7} max={3650} value={form.data_retention_days} onChange={(e) => setForm({ ...form, data_retention_days: e.target.value })} /></div>
          <div><Label>Business GSTIN (Optional)</Label><Input className="font-mono" value={form.gstin} onChange={(e) => setForm({ ...form, gstin: e.target.value.toUpperCase() })} /></div>
        </div>

        <label className="flex items-start gap-2.5 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)]/40 p-3 text-xs cursor-pointer">
          <input type="checkbox" checked={form.ai_consent_given} onChange={(e) => setForm({ ...form, ai_consent_given: e.target.checked })} className="mt-0.5" />
          <span>
            <strong>External AI Consent:</strong> Allow sending extracted bill excerpts to configured external AI providers (Gemini / OpenRouter / OpenAI-compatible) strictly for summarization and assistant answers. Deterministic calculations never leave the server.
          </span>
        </label>

        <Button variant="emerald" onClick={handleSave}><Save className="h-4 w-4" /> Save Settings</Button>
      </Card>

      {sub && (
        <Card className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold flex items-center gap-2"><CreditCard className="h-4 w-4 text-emerald-600" /> Subscription</h2>
            <Badge variant="navy" className="capitalize">{sub.plan_code} · {sub.status}</Badge>
          </div>
          <p className="text-xs text-[var(--foreground-muted)]">
            Usage: {sub.bills_used_this_month} / {sub.monthly_bill_limit} bill analyses this month · Razorpay ({sub.razorpay_mode}):{" "}
            <strong>{sub.razorpay_configured ? "Configured" : "Not configured (production payments are never simulated)"}</strong>
          </p>
          <div className="flex flex-wrap gap-2">
            {(["personal", "professional", "business"] as const).map((p) => (
              <Button key={p} variant="outline" size="sm" onClick={() => handleUpgrade(p)} className="capitalize">
                Upgrade to {p}
              </Button>
            ))}
          </div>
        </Card>
      )}

      <Card className="p-6 space-y-4 border-red-200 dark:border-red-900">
        <h2 className="text-base font-bold">Data Portability &amp; Account Deletion</h2>
        <div className="flex flex-wrap gap-3">
          <a href={`${API_BASE}/auth/me/export`}>
            <Button variant="outline" size="sm"><Download className="h-4 w-4" /> Export Personal Data (JSON)</Button>
          </a>
          <Button variant="danger" size="sm" onClick={handleDeleteAccount}>
            <Trash2 className="h-4 w-4" /> Delete Account
          </Button>
        </div>
      </Card>
    </div>
  );
}
