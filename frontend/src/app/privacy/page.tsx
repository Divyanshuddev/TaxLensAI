import Link from "next/link";
import { TaxLensLogo } from "@/components/brand/logo";

export default function PrivacyPage() {
  return (
    <main className="min-h-screen bg-[var(--background)] py-12 px-4">
      <article className="mx-auto max-w-3xl rounded-xl border border-[var(--border)] bg-[var(--surface)] p-8 space-y-5 text-sm leading-relaxed">
        <Link href="/"><TaxLensLogo size={32} /></Link>
        <h1 className="text-3xl font-bold">Privacy Policy</h1>
        <p className="text-xs text-[var(--foreground-muted)]">Designed around India&apos;s DPDP Act principles (no automatic legal certification claimed).</p>
        <h2 className="text-lg font-semibold">1. What We Store</h2>
        <p>Account metadata, uploaded private bills (stored outside public caches), extracted billing fields, audit results, and optional feedback messages. Sensitive raw bill contents are never logged to application logs.</p>
        <h2 className="text-lg font-semibold">2. External AI Consent</h2>
        <p>By default, TaxLens AI processes bills using deterministic local parsing and Python calculations. Bill text is shared with external AI providers (such as Gemini or OpenRouter) only when you explicitly grant AI consent in Settings and per bill.</p>
        <h2 className="text-lg font-semibold">3. Your Rights</h2>
        <p>You may download a JSON export of your personal data, configure retention duration, delete individual bills (removing stored files), or delete your account at any time from Settings.</p>
        <Link href="/" className="inline-block text-emerald-700 underline text-xs">← Back to home</Link>
      </article>
    </main>
  );
}
