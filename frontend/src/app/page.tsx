"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Upload, ArrowRight, Bookmark, Calculator, ShieldCheck, ScanLine } from "lucide-react";
import { toast } from "sonner";
import { TaxLensLogo } from "@/components/brand/logo";
import { Button } from "@/components/ui/primitives";

export default function LandingPage() {
  const router = useRouter();
  const [dragActive, setDragActive] = useState(false);

  const handleStageFile = (file: File | undefined) => {
    if (!file) return;
    toast.info(`Selected "${file.name}". Continuing to Scan Bill…`);
    router.push("/scan");
  };

  return (
    <div className="relative min-h-screen w-full bg-[var(--background)] text-[var(--foreground)] flex flex-col overflow-x-hidden">
      {/* Subtle topic-related background: ledger dot-grid + soft pastel washes + bill/tax line art */}
      <div aria-hidden="true" className="pointer-events-none select-none fixed inset-0 z-0 overflow-hidden">
        {/* Accounting ledger dot-grid */}
        <div
          className="absolute inset-0 opacity-[0.28] dark:opacity-[0.14]"
          style={{
            backgroundImage: "radial-gradient(var(--border) 1px, transparent 1px)",
            backgroundSize: "26px 26px",
          }}
        />
        {/* Soft corner pastel tints matching theme */}
        <div className="absolute -top-32 -left-32 h-[420px] w-[420px] rounded-full bg-[#BCE5FF]/35 dark:bg-[#BCE5FF]/8 blur-3xl" />
        <div className="absolute top-12 -right-36 h-[400px] w-[400px] rounded-full bg-[#FFE07D]/35 dark:bg-[#FFE07D]/8 blur-3xl" />
        <div className="absolute -bottom-36 left-1/4 h-[380px] w-[380px] rounded-full bg-[#D8BFFF]/30 dark:bg-[#D8BFFF]/8 blur-3xl" />

        {/* Left margin: tilted receipt outline */}
        <svg
          className="hidden md:block absolute top-28 left-[3%] lg:left-[5%] w-36 h-48 opacity-45 dark:opacity-25 -rotate-12 bg-glow-sun"
          viewBox="0 0 120 160"
          fill="none"
        >
          <path
            d="M14 14h92v132l-9-7-9 7-9-7-9 7-9-7-9 7-9-7-9 7-9-7-11 7V14Z"
            fill="#FFE07D"
            fillOpacity="0.4"
            stroke="#1F1F1F"
            strokeWidth="2"
          />
          <rect x="28" y="34" width="44" height="6" rx="3" fill="#1F1F1F" fillOpacity="0.55" />
          <rect x="28" y="54" width="64" height="4" rx="2" fill="#1F1F1F" fillOpacity="0.25" />
          <rect x="28" y="68" width="52" height="4" rx="2" fill="#1F1F1F" fillOpacity="0.25" />
          <rect x="28" y="82" width="60" height="4" rx="2" fill="#1F1F1F" fillOpacity="0.25" />
          <line x1="28" y1="100" x2="92" y2="100" stroke="#1F1F1F" strokeDasharray="4 4" strokeOpacity="0.35" />
          <text x="28" y="122" fill="#F26444" fontSize="18" fontWeight="700" fontFamily="sans-serif">₹</text>
          <rect x="52" y="112" width="40" height="8" rx="4" fill="#1F1F1F" fillOpacity="0.45" />
        </svg>

        {/* Right margin: magnifying glass + % tax badge */}
        <svg
          className="hidden md:block absolute top-24 right-[3%] lg:right-[6%] w-40 h-40 opacity-50 dark:opacity-25 rotate-6 bg-glow-sky"
          viewBox="0 0 140 140"
          fill="none"
        >
          <circle cx="62" cy="60" r="38" fill="#BCE5FF" fillOpacity="0.55" stroke="#1F1F1F" strokeWidth="2.2" />
          <circle cx="62" cy="60" r="24" fill="#FFFFFF" fillOpacity="0.65" stroke="#1F1F1F" strokeDasharray="4 4" strokeWidth="1.5" />
          <text x="48" y="68" fill="#1F1F1F" fontSize="24" fontWeight="800" fontFamily="sans-serif">%</text>
          <line x1="90" y1="88" x2="120" y2="118" stroke="#F26444" strokeWidth="10" strokeLinecap="round" />
          <line x1="90" y1="88" x2="120" y2="118" stroke="#1F1F1F" strokeWidth="1.8" strokeLinecap="round" strokeOpacity="0.35" />
        </svg>

        {/* Subtle GST rate chips tucked on margins */}
        <span className="hidden lg:inline-flex absolute top-[340px] left-[7%] -rotate-6 rounded-xl border-[1.5px] border-[#1F1F1F]/60 bg-[#D8BFFF]/60 dark:bg-[#D8BFFF]/20 px-3 py-1.5 text-xs font-bold text-[#1F1F1F]/70 dark:text-zinc-200 bg-glow-lavender">
          GST · 5%
        </span>
        <span className="hidden lg:inline-flex absolute top-[360px] right-[7%] rotate-6 rounded-xl border-[1.5px] border-[#1F1F1F]/60 bg-[#FFE07D]/65 dark:bg-[#FFE07D]/20 px-3 py-1.5 text-xs font-bold text-[#1F1F1F]/70 dark:text-zinc-200 bg-glow-sun">
          Verified ✓
        </span>
        <span className="hidden lg:inline-flex absolute top-[185px] left-[14%] rotate-12 h-9 w-9 items-center justify-center rounded-full border-[1.5px] border-[#1F1F1F]/50 bg-[#FFFFFF]/80 dark:bg-zinc-800/50 text-sm font-bold text-[#F26444]/85 bg-glow-coral">
          ₹
        </span>

        {/* 1. Mini Calculator (lower-left margin) */}
        <svg
          className="hidden md:block absolute top-[430px] left-[2.5%] lg:left-[4%] w-24 h-28 opacity-45 dark:opacity-25 rotate-6 bg-glow-lavender"
          viewBox="0 0 88 108"
          fill="none"
        >
          <rect x="6" y="6" width="76" height="96" rx="14" fill="#D8BFFF" fillOpacity="0.55" stroke="#1F1F1F" strokeWidth="2" />
          <rect x="16" y="18" width="56" height="22" rx="6" fill="#FFFFFF" fillOpacity="0.85" stroke="#1F1F1F" strokeWidth="1.5" />
          <rect x="46" y="25" width="18" height="7" rx="3.5" fill="#F26444" fillOpacity="0.7" />
          <circle cx="24" cy="56" r="5" fill="#1F1F1F" fillOpacity="0.45" />
          <circle cx="44" cy="56" r="5" fill="#1F1F1F" fillOpacity="0.45" />
          <circle cx="64" cy="56" r="5" fill="#FFE07D" stroke="#1F1F1F" strokeWidth="1.4" />
          <circle cx="24" cy="72" r="5" fill="#1F1F1F" fillOpacity="0.45" />
          <circle cx="44" cy="72" r="5" fill="#1F1F1F" fillOpacity="0.45" />
          <circle cx="64" cy="72" r="5" fill="#BCE5FF" stroke="#1F1F1F" strokeWidth="1.4" />
          <rect x="19" y="84" width="30" height="8" rx="4" fill="#1F1F1F" fillOpacity="0.45" />
          <circle cx="64" cy="88" r="5" fill="#F26444" />
        </svg>

        {/* 2. Verification Shield with Checkmark (lower-right margin) */}
        <svg
          className="hidden md:block absolute top-[450px] right-[2.5%] lg:right-[4.5%] w-24 h-28 opacity-45 dark:opacity-25 -rotate-12 bg-glow-sky"
          viewBox="0 0 96 112"
          fill="none"
        >
          <path
            d="M48 8 86 24v30c0 24-16 42-38 50C26 96 10 78 10 54V24L48 8Z"
            fill="#BCE5FF"
            fillOpacity="0.55"
            stroke="#1F1F1F"
            strokeWidth="2"
          />
          <path
            d="m32 55 11 11 22-24"
            stroke="#F26444"
            strokeWidth="5.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>

        {/* 3. Barcode Strip (far-left mid-height) */}
        <svg
          className="hidden lg:block absolute bottom-[220px] left-[2%] w-28 h-12 opacity-35 dark:opacity-20 -rotate-90 bg-glow-coral"
          viewBox="0 0 112 44"
          fill="none"
        >
          <rect x="4" y="4" width="4" height="36" fill="#1F1F1F" />
          <rect x="12" y="4" width="2" height="36" fill="#1F1F1F" />
          <rect x="18" y="4" width="6" height="36" fill="#1F1F1F" />
          <rect x="28" y="4" width="2" height="36" fill="#1F1F1F" />
          <rect x="34" y="4" width="5" height="36" fill="#1F1F1F" />
          <rect x="44" y="4" width="2" height="36" fill="#1F1F1F" />
          <rect x="50" y="4" width="7" height="36" fill="#1F1F1F" />
          <rect x="61" y="4" width="3" height="36" fill="#1F1F1F" />
          <rect x="68" y="4" width="2" height="36" fill="#1F1F1F" />
          <rect x="74" y="4" width="6" height="36" fill="#1F1F1F" />
          <rect x="85" y="4" width="3" height="36" fill="#1F1F1F" />
          <rect x="92" y="4" width="5" height="36" fill="#1F1F1F" />
          <rect x="102" y="4" width="4" height="36" fill="#1F1F1F" />
        </svg>

        {/* 4. Dashed Circular GST Stamp Seal (bottom-right) */}
        <svg
          className="hidden md:block absolute bottom-12 right-[4%] w-28 h-28 opacity-40 dark:opacity-25 rotate-12 bg-glow-coral"
          viewBox="0 0 110 110"
          fill="none"
        >
          <circle cx="55" cy="55" r="46" fill="#FFE07D" fillOpacity="0.32" stroke="#1F1F1F" strokeWidth="2" strokeDasharray="6 5" />
          <circle cx="55" cy="55" r="34" stroke="#F26444" strokeWidth="1.8" />
          <text x="55" y="53" textAnchor="middle" fill="#1F1F1F" fontSize="16" fontWeight="800" fontFamily="sans-serif">GST</text>
          <text x="55" y="69" textAnchor="middle" fill="#F26444" fontSize="10" fontWeight="700" fontFamily="sans-serif">CHECK</text>
        </svg>

        {/* 5. Rupee Coin Stack (mid-right edge) */}
        <svg
          className="hidden lg:block absolute top-[265px] right-[12%] w-16 h-20 opacity-50 dark:opacity-25 -rotate-6 bg-glow-sun"
          viewBox="0 0 64 80"
          fill="none"
        >
          <ellipse cx="32" cy="60" rx="22" ry="9" fill="#FFE07D" stroke="#1F1F1F" strokeWidth="1.8" />
          <path d="M10 46v14c0 5 9.8 9 22 9s22-4 22-9V46" fill="#FFE07D" fillOpacity="0.8" stroke="#1F1F1F" strokeWidth="1.8" />
          <ellipse cx="32" cy="46" rx="22" ry="9" fill="#FFE07D" stroke="#1F1F1F" strokeWidth="1.8" />
          <path d="M10 32v14c0 5 9.8 9 22 9s22-4 22-9V32" fill="#FFE07D" fillOpacity="0.9" stroke="#1F1F1F" strokeWidth="1.8" />
          <ellipse cx="32" cy="32" rx="22" ry="9" fill="#FFF3C4" stroke="#1F1F1F" strokeWidth="1.8" />
          <text x="32" y="36" textAnchor="middle" fill="#1F1F1F" fontSize="11" fontWeight="800" fontFamily="sans-serif">₹</text>
        </svg>

        {/* 6. Tax Split Pie Chart (upper-left inner margin) */}
        <svg
          className="hidden lg:block absolute top-14 left-[18%] w-16 h-16 opacity-45 dark:opacity-25 -rotate-12 bg-glow-coral"
          viewBox="0 0 64 64"
          fill="none"
        >
          <circle cx="32" cy="32" r="24" fill="#BCE5FF" stroke="#1F1F1F" strokeWidth="1.8" />
          <path d="M32 32V8a24 24 0 0 1 20.8 12L32 32Z" fill="#F26444" stroke="#1F1F1F" strokeWidth="1.8" />
          <path d="M32 32l20.8-12A24 24 0 0 1 44 52.8L32 32Z" fill="#FFE07D" stroke="#1F1F1F" strokeWidth="1.8" />
        </svg>

        {/* 7. GST 18% Stamp Chip (lower-left) */}
        <span className="hidden lg:inline-flex absolute bottom-[110px] left-[8%] rotate-3 rounded-xl border-[1.5px] border-[#1F1F1F]/60 bg-[#BCE5FF]/65 dark:bg-[#BCE5FF]/20 px-3 py-1.5 text-xs font-bold text-[#1F1F1F]/75 dark:text-zinc-200 bg-glow-sky">
          GST · 18%
        </span>

        {/* 8. MRP Check Chip (mid-right lower) */}
        <span className="hidden lg:inline-flex absolute bottom-[210px] right-[8%] -rotate-6 rounded-xl border-[1.5px] border-[#1F1F1F]/60 bg-[#D8BFFF]/65 dark:bg-[#D8BFFF]/20 px-3 py-1.5 text-xs font-bold text-[#1F1F1F]/75 dark:text-zinc-200 bg-glow-lavender">
          MRP ✓
        </span>

        {/* 9. 0% Exempt Chip (bottom center-left) */}
        <span className="hidden lg:inline-flex absolute bottom-8 left-[22%] -rotate-3 rounded-xl border-[1.5px] border-[#1F1F1F]/55 bg-[#FFFFFF]/80 dark:bg-zinc-800/50 px-2.5 py-1 text-[11px] font-bold text-[#F26444]/85 bg-glow-coral">
          0% Exempt
        </span>

        {/* 10. Folded Invoice Sheet (bottom-left far corner) */}
        <svg
          className="hidden md:block absolute bottom-6 left-[2%] w-24 h-28 opacity-40 dark:opacity-20 rotate-12 bg-glow-sun"
          viewBox="0 0 90 110"
          fill="none"
        >
          <path d="M12 10h46l20 20v70H12V10Z" fill="#FFFFFF" fillOpacity="0.85" stroke="#1F1F1F" strokeWidth="2" />
          <path d="M58 10v20h20" fill="#FFE07D" stroke="#1F1F1F" strokeWidth="1.8" />
          <rect x="22" y="42" width="44" height="5" rx="2.5" fill="#1F1F1F" fillOpacity="0.45" />
          <rect x="22" y="56" width="34" height="4" rx="2" fill="#1F1F1F" fillOpacity="0.25" />
          <rect x="22" y="68" width="42" height="4" rx="2" fill="#1F1F1F" fillOpacity="0.25" />
          <rect x="22" y="82" width="26" height="6" rx="3" fill="#F26444" fillOpacity="0.6" />
        </svg>
      </div>

      <div className="relative z-10 pointer-events-none w-full max-w-7xl mx-auto flex-1 flex flex-col px-5 sm:px-8 lg:px-12 py-6 space-y-10 [&>*]:pointer-events-auto">
          {/* Header */}
          <header className="flex flex-wrap items-center justify-between gap-4">
            <Link href="/" className="flex items-center gap-3">
              <TaxLensLogo size={32} />
            </Link>
            <div className="flex items-center gap-2">
              <Link href="/calculator" className="hidden sm:inline-flex h-9 items-center px-3.5 rounded-xl border-[1.5px] border-[var(--border)] text-xs font-semibold hover:bg-[var(--surface-muted)]">
                Calculator
              </Link>
              <Link href="/rules" className="hidden sm:inline-flex h-9 items-center px-3.5 rounded-xl border-[1.5px] border-[var(--border)] text-xs font-semibold hover:bg-[var(--surface-muted)]">
                Rules
              </Link>
              <Link href="/login">
                <Button variant="primary" size="sm">Sign in</Button>
              </Link>
              <Link href="/register">
                <Button variant="coral" size="sm">Get started</Button>
              </Link>
            </div>
          </header>

          {/* Hero Row */}
          <div className="pointer-events-none max-w-3xl mx-auto text-center space-y-5 py-4 [&>*]:pointer-events-auto">
            <span className="inline-flex items-center rounded-lg bg-[#FFE07D] border-[1.5px] border-[#1F1F1F] px-3 py-1 text-xs font-bold text-[#1F1F1F]">
              Simple Indian Bill Checker
            </span>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-[1.1] text-[var(--foreground)]">
              Know what you&apos;re paying for.
            </h1>
            <p className="text-base text-[var(--foreground-muted)] max-w-lg mx-auto">
              Upload any receipt or bill. We check the math, GST rates, and extra fees in plain English.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-1">
              <Link href="/scan">
                <Button variant="coral" size="lg">
                  Scan a bill <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/gstin">
                <Button variant="outline" size="lg">Check a GSTIN</Button>
              </Link>
            </div>

            <div className="max-w-md mx-auto pt-3">
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  handleStageFile(e.dataTransfer.files?.[0]);
                }}
                className={`rounded-2xl border-[1.5px] border-dashed border-[#1F1F1F] p-8 text-center transition-colors ${
                  dragActive ? "bg-[#FFE07D]/60" : "bg-[#BCE5FF]/55 dark:bg-[#192c3b]"
                }`}
              >
                <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#1F1F1F] text-[#FFE07D]">
                  <Upload className="h-5 w-5" />
                </div>
                <p className="text-sm font-bold text-[#1F1F1F] dark:text-white">Drop your bill PDF or photo</p>
                <label className="mt-4 inline-flex h-10 cursor-pointer items-center gap-2 rounded-xl bg-[#F26444] px-5 text-sm font-semibold text-white hover:bg-[#E15233]">
                  Choose file
                  <input
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png,.webp,.heic,.heif"
                    className="hidden"
                    onChange={(e) => handleStageFile(e.target.files?.[0])}
                  />
                </label>
                <p className="mt-3 text-[11px] font-medium text-[#1F1F1F]/70 dark:text-zinc-300">
                  Private by default · Exact math, zero AI guessing
                </p>
              </div>
            </div>
          </div>

          {/* 3 Pastel Highlight Cards matching reference */}
          <div className="grid md:grid-cols-3 gap-5">
            <div className="rounded-2xl border-[1.5px] border-[#1F1F1F] bg-[#FFE07D] p-5 flex flex-col justify-between min-h-[185px] text-[#1F1F1F]">
              <div>
                <div className="flex items-center justify-between">
                  <span className="rounded-lg bg-[#1F1F1F] px-2.5 py-1 text-[11px] font-semibold text-white">Sample Bill</span>
                  <Bookmark className="h-4 w-4 fill-[#1F1F1F]" />
                </div>
                <h2 className="mt-4 text-lg font-bold leading-snug">Restaurant service charge flagged</h2>
              </div>
              <div className="mt-4 space-y-2">
                <p className="text-xs text-[#1F1F1F]/80">Optional ₹200 tip added without asking — easy to spot.</p>
                <div className="flex justify-end">
                  <Link href="/register"><Button variant="coral" size="sm">Try free</Button></Link>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border-[1.5px] border-[#1F1F1F] bg-[#D8BFFF] p-5 flex flex-col justify-between min-h-[185px] text-[#1F1F1F]">
              <div>
                <div className="flex items-center justify-between">
                  <span className="rounded-lg bg-[#FFE07D] border border-[#1F1F1F]/70 px-2.5 py-1 text-[11px] font-semibold">GST Check</span>
                  <Calculator className="h-4 w-4" />
                </div>
                <h2 className="mt-4 text-lg font-bold leading-snug">Exact 5%, 18% &amp; 0% tax math</h2>
              </div>
              <div className="mt-4 space-y-2">
                <p className="text-xs text-[#1F1F1F]/80">Includes Sep 2025 GST 2.0 updates for hotels &amp; insurance.</p>
                <div className="flex justify-end">
                  <Link href="/calculator"><Button variant="coral" size="sm">Calculator</Button></Link>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border-[1.5px] border-[#1F1F1F] bg-[#BCE5FF] p-5 flex flex-col justify-between min-h-[185px] text-[#1F1F1F]">
              <div>
                <div className="flex items-center justify-between">
                  <span className="rounded-lg bg-[#D8BFFF] border border-[#1F1F1F]/70 px-2.5 py-1 text-[11px] font-semibold">Tax ID</span>
                  <ShieldCheck className="h-4 w-4" />
                </div>
                <h2 className="mt-4 text-lg font-bold leading-snug">Instant GSTIN format check</h2>
              </div>
              <div className="mt-4 space-y-2">
                <p className="text-xs text-[#1F1F1F]/80">Validates state code, PAN pattern &amp; official checksum.</p>
                <div className="flex justify-end">
                  <Link href="/gstin"><Button variant="coral" size="sm">Check ID</Button></Link>
                </div>
              </div>
            </div>
          </div>

          {/* Bottom Split: 3 Simple Steps + Dark CTA Card */}
          <div className="grid lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 rounded-2xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] p-6 flex flex-col justify-between">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold">How it works</h3>
                <Link href="/tax-intelligence" className="text-xs font-semibold text-[#F26444] hover:underline">
                  22 supported bills
                </Link>
              </div>
              <div className="divide-y divide-[var(--border-subtle)] text-sm">
                {[
                  ["01", "Upload your bill", "Drop a PDF or clear photo", "#FFE07D"],
                  ["02", "We check math & rules", "Exact tax & fee check", "#D8BFFF"],
                  ["03", "Get a plain answer", "Download PDF or complaint", "#BCE5FF"],
                ].map(([num, title, sub, color]) => (
                  <div key={num} className="py-3 flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <span
                        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-[1.5px] border-[#1F1F1F] text-[11px] font-bold text-[#1F1F1F]"
                        style={{ backgroundColor: color }}
                      >
                        {num}
                      </span>
                      <span className="font-semibold">{title}</span>
                    </div>
                    <span className="text-xs text-[var(--foreground-muted)] hidden sm:inline">{sub}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-4 rounded-2xl bg-[#262626] text-white p-6 flex flex-col justify-between">
              <div className="space-y-3">
                <p className="text-xs text-zinc-400">Independent &amp; private</p>
                <span className="inline-flex rounded-lg bg-[#FFE07D] px-2.5 py-1 text-[11px] font-bold text-[#1F1F1F]">
                  Free to start
                </span>
                <p className="text-lg font-bold leading-snug">
                  Spot extra charges before you pay.
                </p>
              </div>
              <Link href="/register" className="mt-5">
                <Button variant="coral" size="lg" className="w-full">
                  <ScanLine className="h-4 w-4" /> Create account
                </Button>
              </Link>
            </div>
          </div>

          {/* Minimal Footer */}
          <footer className="mt-auto pt-5 border-t border-[var(--border-subtle)] flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-[var(--foreground-muted)]">
            <span>TaxLens AI — Informational tool, not government-affiliated or legal advice.</span>
            <div className="flex gap-5">
              <Link href="/terms" className="hover:text-[var(--foreground)]">Terms</Link>
              <Link href="/privacy" className="hover:text-[var(--foreground)]">Privacy</Link>
              <Link href="/disclaimer" className="hover:text-[var(--foreground)]">Disclaimer</Link>
            </div>
          </footer>
      </div>
    </div>
  );
}
