"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { toast } from "sonner";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button, Card, Input, Label } from "@/components/ui/primitives";
import { PasswordInput } from "@/components/ui/password-input";
import { apiFetch } from "@/lib/api";

function ResetForm() {
  const params = useSearchParams();
  const router = useRouter();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      toast.success("Password updated. Please sign in.");
      router.push("/login");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Reset failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="w-full max-w-md p-8">
      <div className="mb-6 flex flex-col items-center text-center">
        <Link href="/"><TaxLensLogo size={38} /></Link>
        <h1 className="mt-4 text-xl font-bold">Choose a new password</h1>
      </div>
      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <Label htmlFor="rp-token">Reset Token</Label>
          <Input id="rp-token" required value={token} onChange={(e) => setToken(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="rp-pw">New Password (min 8 chars)</Label>
          <PasswordInput id="rp-pw" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
        </div>
        <Button type="submit" variant="emerald" className="w-full" disabled={loading}>
          {loading ? "Updating…" : "Update Password"}
        </Button>
      </form>
    </Card>
  );
}

export default function ResetPasswordPage() {
  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-[var(--background)]">
      <Suspense fallback={null}><ResetForm /></Suspense>
    </main>
  );
}
