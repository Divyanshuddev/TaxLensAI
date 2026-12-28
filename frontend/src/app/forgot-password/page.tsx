"use client";

import React, { useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button, Card, Input, Label } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch<{ message: string; reset_token_preview?: string | null }>(
        "/auth/forgot-password",
        { method: "POST", body: JSON.stringify({ email }) }
      );
      toast.success(res.message);
      if (res.reset_token_preview) setPreview(res.reset_token_preview);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-[var(--background)]">
      <Card className="w-full max-w-md p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <Link href="/"><TaxLensLogo size={38} /></Link>
          <h1 className="mt-4 text-xl font-bold">Reset your password</h1>
          <p className="mt-1 text-xs text-[var(--foreground-muted)]">Enter your account email to receive a reset token.</p>
        </div>
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <Label htmlFor="fp-email">Email</Label>
            <Input id="fp-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Sending…" : "Send Reset Link"}
          </Button>
        </form>
        {preview && (
          <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 break-all">
            <p className="font-semibold">Development Mode (SMTP unconfigured)</p>
            <p className="mt-1 font-mono">{preview}</p>
            <Link href={`/reset-password?token=${encodeURIComponent(preview)}`} className="mt-2 inline-block underline font-semibold">
              Continue to Reset Password
            </Link>
          </div>
        )}
        <p className="mt-5 text-center text-xs"><Link href="/login" className="underline text-[var(--foreground-muted)]">Back to Sign In</Link></p>
      </Card>
    </main>
  );
}
