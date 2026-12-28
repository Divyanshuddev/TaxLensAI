"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { UserPlus } from "lucide-react";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button, Card, Input, Label, Select } from "@/components/ui/primitives";
import { PasswordInput } from "@/components/ui/password-input";
import { apiFetch } from "@/lib/api";
import type { User } from "@/lib/types";
import { INDIAN_STATES } from "@/lib/gstin";

const schema = z.object({
  full_name: z.string().min(2, "Enter your full name."),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
  state: z.string().optional(),
  ai_consent_given: z.boolean().optional(),
});

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [submitting, setSubmitting] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { ai_consent_given: false },
  });

  const onSubmit = async (values: FormValues) => {
    setSubmitting(true);
    try {
      const res = await apiFetch<{ user: User; verification_token_preview?: string | null }>("/auth/register", {
        method: "POST",
        body: JSON.stringify(values),
      });
      qc.setQueryData(["me"], res.user);
      toast.success("Account created!");
      if (res.verification_token_preview) {
        toast.info(`Dev email verification token: ${res.verification_token_preview.slice(0, 12)}… (verify on Settings)`);
      }
      router.push("/overview");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center p-4 bg-[var(--background)]">
      <Card className="w-full max-w-md p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <Link href="/"><TaxLensLogo size={40} /></Link>
          <h1 className="mt-5 text-2xl font-bold tracking-tight">Create your account</h1>
          <p className="mt-1 text-sm text-[var(--foreground-muted)]">Start auditing bills securely in minutes.</p>
        </div>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <Label htmlFor="full_name">Full Name</Label>
            <Input id="full_name" autoComplete="name" {...register("full_name")} />
            {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>}
          </div>
          <div>
            <Label htmlFor="email">Email Address</Label>
            <Input id="email" type="email" autoComplete="email" {...register("email")} />
            {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          </div>
          <div>
            <Label htmlFor="password">Password (min. 8 characters)</Label>
            <PasswordInput id="password" autoComplete="new-password" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
          </div>
          <div>
            <Label htmlFor="state">State / Union Territory (Optional)</Label>
            <Select id="state" {...register("state")}>
              <option value="">Select state…</option>
              {INDIAN_STATES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </Select>
          </div>
          <label className="flex items-start gap-2.5 text-xs text-[var(--foreground-muted)] cursor-pointer">
            <input type="checkbox" className="mt-0.5 rounded" {...register("ai_consent_given")} />
            <span>
              Optional: Allow sharing extracted bill excerpts with configured external AI providers for plain-language summaries. You can change this anytime in Settings.
            </span>
          </label>
          <Button type="submit" variant="emerald" className="w-full" disabled={submitting}>
            <UserPlus className="h-4 w-4" />
            {submitting ? "Creating account…" : "Create Account"}
          </Button>
        </form>
        <p className="mt-5 text-center text-[11px] text-[var(--foreground-muted)]">
          By registering you agree to our{" "}
          <Link href="/terms" className="underline">Terms</Link>,{" "}
          <Link href="/privacy" className="underline">Privacy Policy</Link>, and{" "}
          <Link href="/disclaimer" className="underline">Disclaimer</Link>.
        </p>
        <p className="mt-4 text-center text-xs text-[var(--foreground-muted)]">
          Already registered?{" "}
          <Link href="/login" className="font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
    </main>
  );
}
