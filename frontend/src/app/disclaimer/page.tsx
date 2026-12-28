import Link from "next/link";
import { TaxLensLogo } from "@/components/brand/logo";

export default function DisclaimerPage() {
  return (
    <main className="min-h-screen bg-[var(--background)] py-12 px-4">
      <article className="mx-auto max-w-3xl rounded-xl border border-[var(--border)] bg-[var(--surface)] p-8 space-y-5 text-sm leading-relaxed">
        <Link href="/"><TaxLensLogo size={32} /></Link>
        <h1 className="text-3xl font-bold">Legal &amp; Regulatory Disclaimer</h1>
        <p>TaxLens AI is an independent informational software tool and is <strong>not</strong> endorsed by, affiliated with, or operated by the Government of India, CBIC, GSTN, GST Council, CCPA, or any State Government department.</p>
        <p>Tax laws, HSN/SAC schedules, state electricity/water tariffs, stamp duties, and judicial rulings change frequently. Always verify findings against the original printed invoice and official Gazette notifications, or consult a qualified Chartered Accountant or advocate before making formal claims.</p>
        <p>Findings labeled &ldquo;Potential Violation&rdquo;, &ldquo;Needs Info&rdquo;, or &ldquo;Needs Review&rdquo; indicate situations that depend on facts outside the printed receipt (for example, whether a service charge tip was voluntarily approved or whether a restaurant is inside specified hotel premises). TaxLens AI never classifies any merchant as fraudulent and does not guarantee refunds or legal outcomes.</p>
        <Link href="/" className="inline-block text-emerald-700 underline text-xs">← Back to home</Link>
      </article>
    </main>
  );
}
