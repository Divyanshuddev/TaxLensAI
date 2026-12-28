"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Bookmark, BookmarkCheck, ScanLine, Calculator, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AnalyticsSummary, BillSummary } from "@/lib/types";
import { formatINR, formatIndianDate, statusLabel } from "@/lib/format";
import { Button, Card, Skeleton } from "@/components/ui/primitives";

const PASTEL_CARDS = [
  { bg: "bg-[#FFE07D] dark:bg-[#3a321a]", pill: "bg-[#1F1F1F] text-white" },
  { bg: "bg-[#D8BFFF] dark:bg-[#2c223b]", pill: "bg-[#FFE07D] text-[#1F1F1F] border border-[#1F1F1F]/70" },
  { bg: "bg-[#BCE5FF] dark:bg-[#192c3b]", pill: "bg-[#D8BFFF] text-[#1F1F1F] border border-[#1F1F1F]/70" },
];

const AVATAR_BG = ["bg-[#FFE07D]", "bg-[#D8BFFF]", "bg-[#BCE5FF]", "bg-[#FED7AA]", "bg-[#BBF7D0]"];

const FILTER_PILLS = [
  { key: "all", label: "All bills" },
  { key: "restaurant", label: "Restaurant" },
  { key: "hotel", label: "Hotel" },
  { key: "retail", label: "Shopping" },
  { key: "mobile_recharge", label: "Telecom" },
];

export default function OverviewPage() {
  const [filter, setFilter] = useState("all");

  const { data: bills = [], isLoading } = useQuery<BillSummary[]>({
    queryKey: ["bills", "overview"],
    queryFn: () => apiFetch("/bills?limit=20"),
  });

  const { data: analytics } = useQuery<AnalyticsSummary>({
    queryKey: ["analytics-summary"],
    queryFn: () => apiFetch("/analytics/summary"),
  });

  const { data: sub } = useQuery<{
    plan_code: string;
    bills_used_this_month: number;
    monthly_bill_limit: number;
  }>({
    queryKey: ["subscription-me"],
    queryFn: () => apiFetch("/subscriptions/me"),
  });

  const filteredBills = useMemo(() => {
    if (filter === "all") return bills;
    return bills.filter((b) => b.category === filter || (filter === "mobile_recharge" && b.category === "internet"));
  }, [bills, filter]);

  const topThree = filteredBills.slice(0, 3);
  const totalToCheck = (analytics?.confirmed_discrepancies ?? 0) + (analytics?.potential_overpayments ?? 0);

  return (
    <div className="space-y-6">
      {/* Title Row + Filter Pills matching reference */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <h1 className="text-2xl sm:text-[26px] font-bold tracking-tight text-[var(--foreground)]">
          My bills
        </h1>
        <div className="flex flex-wrap gap-2">
          {FILTER_PILLS.map((p) => {
            const active = filter === p.key;
            return (
              <button
                key={p.key}
                type="button"
                onClick={() => setFilter(p.key)}
                className={`h-9 px-3.5 rounded-xl text-xs font-semibold border-[1.5px] transition-colors cursor-pointer ${
                  active
                    ? "bg-[#1F1F1F] text-white border-[#1F1F1F] dark:bg-[#FFE07D] dark:text-[#1F1F1F] dark:border-[#FFE07D]"
                    : "bg-[var(--surface)] text-[var(--foreground)] border-[var(--border)] hover:bg-[var(--surface-muted)]"
                }`}
              >
                {p.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Top Row: 3 Pastel Feature / Bill Cards */}
      {isLoading ? (
        <div className="grid md:grid-cols-3 gap-5">
          <Skeleton className="h-[205px]" />
          <Skeleton className="h-[205px]" />
          <Skeleton className="h-[205px]" />
        </div>
      ) : (
        <div className="grid md:grid-cols-3 gap-5">
          {[0, 1, 2].map((idx) => {
            const theme = PASTEL_CARDS[idx];
            const bill = topThree[idx];

            if (bill) {
              const cov = Math.min(100, Math.max(10, Number(bill.evidence_coverage_percent ?? 50)));
              const hasIssues =
                Number(bill.confirmed_discrepancy || 0) > 0 || Number(bill.potential_discrepancy || 0) > 0;
              return (
                <div
                  key={bill.id}
                  className={`${theme.bg} rounded-2xl border-[1.5px] border-[#1F1F1F] p-5 flex flex-col justify-between min-h-[205px]`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className={`inline-flex items-center rounded-lg px-2.5 py-1 text-[11px] font-semibold capitalize ${theme.pill}`}>
                        {bill.category.replace("_", " ")}
                      </span>
                      {hasIssues ? (
                        <Bookmark className="h-4 w-4 fill-[#1F1F1F] text-[#1F1F1F] dark:fill-white dark:text-white" />
                      ) : (
                        <BookmarkCheck className="h-4 w-4 text-[#1F1F1F] dark:text-white" />
                      )}
                    </div>
                    <h2 className="mt-4 text-[18px] font-bold leading-snug line-clamp-2 text-[#1F1F1F] dark:text-white">
                      {bill.merchant_name || bill.title}
                    </h2>
                  </div>

                  <div className="mt-5 space-y-3">
                    <div>
                      <div className="flex items-center justify-between text-[11px] font-semibold text-[#1F1F1F]/80 dark:text-zinc-200 mb-1.5">
                        <span>Check completeness</span>
                        <span>{Math.round(cov)}% checked</span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-[#1F1F1F]/15 overflow-hidden">
                        <div className="h-full rounded-full bg-[#1F1F1F] dark:bg-white" style={{ width: `${cov}%` }} />
                      </div>
                    </div>

                    <div className="flex items-center justify-between gap-2 pt-1">
                      <div className="flex items-center">
                        <span className="inline-flex h-8 items-center rounded-full border-[1.5px] border-[#1F1F1F] bg-white px-2.5 text-xs font-bold font-display text-[#1F1F1F] tabular-nums">
                          {formatINR(bill.grand_total, 0)}
                        </span>
                        {hasIssues && (
                          <span className="-ml-2 inline-flex h-8 items-center rounded-full border-[1.5px] border-[#1F1F1F] bg-[#1F1F1F] px-2.5 text-[10px] font-bold text-white">
                            Check
                          </span>
                        )}
                      </div>
                      <Link href={`/bills/${bill.id}`}>
                        <Button variant="coral" size="sm" className="px-4 rounded-xl">
                          Continue
                        </Button>
                      </Link>
                    </div>
                  </div>
                </div>
              );
            }

            // Clean real quick-action card when user has fewer than 3 bills in this filter
            const fallbacks = [
              {
                pill: "Upload",
                title: "Scan your next bill PDF or photo",
                sub: "Math + GST rules checked",
                metric: "22 types",
                href: "/scan",
                cta: "Scan bill",
                Icon: ScanLine,
              },
              {
                pill: "Calculator",
                title: "Check exact GST on any amount",
                sub: "Inclusive or exclusive",
                metric: "Exact math",
                href: "/calculator",
                cta: "Open tool",
                Icon: Calculator,
              },
              {
                pill: "GSTIN",
                title: "Verify a seller's 15-digit tax ID",
                sub: "Format & Mod-36 checksum",
                metric: "Instant",
                href: "/gstin",
                cta: "Check ID",
                Icon: ShieldCheck,
              },
            ];
            const fb = fallbacks[idx];
            const Icon = fb.Icon;
            return (
              <div
                key={`empty-${idx}`}
                className={`${theme.bg} rounded-2xl border-[1.5px] border-[#1F1F1F] p-5 flex flex-col justify-between min-h-[205px]`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className={`inline-flex items-center rounded-lg px-2.5 py-1 text-[11px] font-semibold ${theme.pill}`}>
                      {fb.pill}
                    </span>
                    <Icon className="h-4 w-4 text-[#1F1F1F] dark:text-white" />
                  </div>
                  <h2 className="mt-4 text-[18px] font-bold leading-snug text-[#1F1F1F] dark:text-white">
                    {fb.title}
                  </h2>
                </div>
                <div className="mt-5 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-[11px] font-semibold text-[#1F1F1F]/70 dark:text-zinc-300">{fb.sub}</p>
                    <p className="text-xs font-bold text-[#1F1F1F] dark:text-white mt-0.5">{fb.metric}</p>
                  </div>
                  <Link href={fb.href}>
                    <Button variant="coral" size="sm" className="px-4 rounded-xl">
                      {fb.cta}
                    </Button>
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Bottom Split: Left Recent Checks Table + Right Dark Highlight Card */}
      <div className="grid lg:grid-cols-12 gap-5 items-stretch">
        <Card className="lg:col-span-8 p-5 sm:p-6 flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold tracking-tight">Recent bills</h2>
            <Link href="/bills" className="text-xs font-semibold text-[#F26444] hover:underline">
              View all bills
            </Link>
          </div>

          {filteredBills.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center py-10 text-center">
              <p className="text-sm font-semibold">No bills in this category yet</p>
              <p className="text-xs text-[var(--foreground-muted)] mt-1">Upload a PDF or photo to get started.</p>
              <Link href="/scan" className="mt-4">
                <Button variant="coral" size="sm">Scan your first bill</Button>
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[11px] font-semibold text-[var(--foreground-muted)]">
                    <th className="pb-3 pr-3 font-medium">Bill</th>
                    <th className="pb-3 px-3 font-medium">Status</th>
                    <th className="pb-3 pl-3 text-right font-medium">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {filteredBills.slice(0, 5).map((b, i) => (
                    <tr key={b.id} className="group">
                      <td className="py-3 pr-3">
                        <Link href={`/bills/${b.id}`} className="block group-hover:text-[#F26444] transition-colors">
                          <p className="font-semibold text-[13px] text-[var(--foreground)] group-hover:text-[#F26444]">
                            {String(i + 1).padStart(2, "0")}. {b.merchant_name || b.title}
                          </p>
                          <p className="text-[11px] text-[var(--foreground-muted)] capitalize">
                            {b.category.replace("_", " ")} · {formatIndianDate(b.invoice_date)}
                          </p>
                        </Link>
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2.5">
                          <span
                            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-[1.5px] border-[#1F1F1F] text-[10px] font-bold text-[#1F1F1F] ${
                              AVATAR_BG[i % AVATAR_BG.length]
                            }`}
                          >
                            {(b.merchant_name || b.title).slice(0, 1).toUpperCase()}
                          </span>
                          <span className="text-xs font-medium text-[var(--foreground)] whitespace-nowrap">
                            {statusLabel(b.latest_assessment || b.status)}
                          </span>
                        </div>
                      </td>
                      <td className="py-3 pl-3 text-right font-display text-sm font-bold tabular-nums whitespace-nowrap">
                        {formatINR(b.grand_total)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        {/* Right Dark Charcoal Spotlight Card matching reference */}
        <div className="lg:col-span-4 rounded-2xl bg-[#262626] text-white p-6 flex flex-col justify-between min-h-[280px]">
          <div className="space-y-4">
            <p className="text-xs text-zinc-400 font-medium">
              {sub ? `${sub.bills_used_this_month} of ${sub.monthly_bill_limit} monthly checks used` : "Evidence-backed bill check"}
            </p>
            <span className="inline-flex items-center rounded-lg bg-[#FFE07D] px-3 py-1 text-xs font-bold text-[#1F1F1F] capitalize">
              {sub ? `${sub.plan_code} plan` : "GST & Rules"}
            </span>
            <h3 className="text-xl font-bold leading-snug">
              {totalToCheck > 0
                ? `${formatINR(totalToCheck, 0)} flagged across ${analytics?.total_bills ?? 0} checked bills`
                : "Upload a bill and spot extra charges fast"}
            </h3>
            <p className="text-xs text-zinc-400">Rules covered right now</p>
            <div className="flex items-center">
              {["5%", "18%", "0%"].map((chip, idx) => (
                <span
                  key={chip}
                  className={`${idx > 0 ? "-ml-2" : ""} flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#262626] text-[10px] font-bold text-[#1F1F1F] ${
                    AVATAR_BG[idx]
                  }`}
                >
                  {chip}
                </span>
              ))}
              <span className="-ml-2 flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#262626] bg-[#FFE07D] text-[10px] font-bold text-[#1F1F1F]">
                +22
              </span>
            </div>
          </div>

          <Link href="/scan" className="mt-6">
            <Button variant="coral" size="lg" className="w-full rounded-xl">
              Scan a bill
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
