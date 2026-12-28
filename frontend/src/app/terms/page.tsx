import Link from "next/link";
import { TaxLensLogo } from "@/components/brand/logo";

export default function TermsPage() {
  return (
    <main className="min-h-screen bg-[var(--background)] py-12 px-4">
      <article className="mx-auto max-w-3xl rounded-xl border border-[var(--border)] bg-[var(--surface)] p-8 space-y-5 text-sm leading-relaxed">
        <Link href="/"><TaxLensLogo size={32} /></Link>
        <h1 className="text-3xl font-bold">Terms of Service</h1>
        <p className="text-xs text-[var(--foreground-muted)]">Effective: December 2026</p>
        <p>TaxLens AI provides software tools to extract billing data, perform deterministic tax and arithmetic calculations, reference public Indian government regulations, and prepare user-editable draft communications.</p>
        <h2 className="text-lg font-semibold">1. Acceptable Use</h2>
        <p>You may upload only documents you own or are legally authorized to process. Uploading executable payloads, attempting to bypass authentication, or probing other users&apos; resources is strictly prohibited.</p>
        <h2 className="text-lg font-semibold">2. No Automated Legal Filings</h2>
        <p>TaxLens AI never submits complaints, tax returns, or legal notices automatically. You remain solely responsible for reviewing and verifying any document before sending it to a merchant or authority.</p>
        <h2 className="text-lg font-semibold">3. Subscriptions</h2>
        <p>Paid plans are billed through official Razorpay APIs. Usage limits reset monthly. No refund or outcome guarantees apply to third-party merchant disputes.</p>
        <Link href="/" className="inline-block text-emerald-700 underline text-xs">← Back to home</Link>
      </article>
    </main>
  );
}
