"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { LogIn } from "lucide-react";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button, Card, Input, Label } from "@/components/ui/primitives";
import { PasswordInput } from "@/components/ui/password-input";
import { apiFetch } from "@/lib/api";
import type { User } from "@/lib/types";

const schema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

type FormValues = z.infer<typeof schema>;

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const qc = useQueryClient();
  const [submitting, setSubmitting] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (values: FormValues) => {
    setSubmitting(true);
    try {
      const res = await apiFetch<{ user: User }>("/auth/login", {
        method: "POST",
        body: JSON.stringify(values),
      });
      qc.setQueryData(["me"], res.user);
      toast.success("Welcome back to TaxLens AI.");
      const next = params.get("next");
      router.push(next && next.startsWith("/") && !next.startsWith("//") ? next : "/overview");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="w-full max-w-md p-8">
      <div className="mb-6 flex flex-col items-center text-center">
        <Link href="/"><TaxLensLogo size={40} /></Link>
        <h1 className="mt-5 text-2xl font-bold tracking-tight">Sign in to TaxLens AI</h1>
        <p className="mt-1 text-sm text-[var(--foreground-muted)]">Access your private bill audits and reports.</p>
      </div>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <Label htmlFor="email">Email Address</Label>
          <Input id="email" type="email" autoComplete="email" {...register("email")} />
          {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
        </div>
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <Label htmlFor="password" className="mb-0">Password</Label>
            <Link href="/forgot-password" className="text-xs text-emerald-700 dark:text-emerald-400 hover:underline">
              Forgot password?
            </Link>
          </div>
          <PasswordInput id="password" autoComplete="current-password" {...register("password")} />
          {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
        </div>
        <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
          <LogIn className="h-4 w-4" />
          {submitting ? "Signing in…" : "Sign In"}
        </Button>
      </form>
      <p className="mt-6 text-center text-xs text-[var(--foreground-muted)]">
        New to TaxLens AI?{" "}
        <Link href="/register" className="font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">
          Create an account
        </Link>
      </p>
    </Card>
  );
}

export default function LoginPage() {
  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-[var(--background)]">
      <Suspense fallback={<div className="text-sm text-[var(--foreground-muted)]">Loading…</div>}>
        <LoginForm />
      </Suspense>
    </main>
  );
}
