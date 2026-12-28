"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { toast } from "sonner";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button, Card, Input, Label } from "@/components/ui/primitives";
import { apiFetch } from "@/lib/api";

function VerifyForm() {
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [done, setDone] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/verify-email", { method: "POST", body: JSON.stringify({ token }) });
      setDone(true);
      toast.success("Email verified!");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Verification failed.");
    }
  };

  return (
    <Card className="w-full max-w-md p-8 text-center">
      <div className="mb-5 flex justify-center"><Link href="/"><TaxLensLogo size={38} /></Link></div>
      <h1 className="text-xl font-bold mb-2">Verify your email</h1>
      {done ? (
        <div className="space-y-4">
          <p className="text-sm text-emerald-700 dark:text-emerald-400">Your email address is verified.</p>
          <Link href="/overview"><Button variant="emerald" className="w-full">Go to Dashboard</Button></Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4 text-left">
          <div>
            <Label htmlFor="vt">Verification Token</Label>
            <Input id="vt" required value={token} onChange={(e) => setToken(e.target.value)} />
          </div>
          <Button type="submit" variant="primary" className="w-full">Verify Email</Button>
        </form>
      )}
    </Card>
  );
}

export default function VerifyEmailPage() {
  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-[var(--background)]">
      <Suspense fallback={null}><VerifyForm /></Suspense>
    </main>
  );
}
