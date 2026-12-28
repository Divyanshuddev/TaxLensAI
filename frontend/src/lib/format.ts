import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatINR(value: number | string | null | undefined, digits = 2): string {
  if (value === null || value === undefined || value === "") return "—";
  const num = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(num)) return "—";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(num);
}

export function formatIndianNumber(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  const num = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(num)) return "—";
  return new Intl.NumberFormat("en-IN").format(num);
}

export function formatIndianDate(value: string | null | undefined): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(d);
}

export function statusLabel(status: string | null | undefined): string {
  const map: Record<string, string> = {
    verified_correct: "Looks Good",
    confirmed_calculation_error: "Overcharge / Math Error",
    potential_regulatory_violation: "Please Check This",
    requires_additional_information: "Needs Your Input",
    requires_professional_review: "Worth Double-Checking",
    unable_to_verify: "Can't Confirm Yet",
    verified_clean: "Looks Good",
    minor_review: "A Few Things to Check",
    discrepancies_found: "Issues Found",
    insufficient_data: "Missing Bill Details",
    strong: "Full Rule Check",
    partial: "Partial Rule Check",
    arithmetic_only: "Math Check Only",
    uploaded: "Uploaded",
    processing: "Checking…",
    needs_review: "Needs a Quick Check",
    analyzed: "Checked",
    failed: "Couldn't Read Bill",
    cancelled: "Cancelled",
  };
  return status ? map[status] ?? status.replaceAll("_", " ") : "—";
}

export function coverageHint(percent: number | string | null | undefined): string {
  const n = Number(percent ?? 0);
  if (n >= 80) return "We checked most details on this bill against our rules.";
  if (n >= 55) return "We checked the main totals, but a few details are missing or need confirmation.";
  return "Some key bill details were missing, so treat this as a quick math check only.";
}

export function verdictHeadline(assessment: string | null | undefined, confirmed: number, potential: number): string {
  if (assessment === "verified_clean") return "Everything we checked on this bill looks right.";
  if (assessment === "insufficient_data") return "We need a few bill details before we can finish checking.";
  if (confirmed > 0 && potential > 0) {
    return `We found a math/tax error of ${formatINR(confirmed)}, plus ${formatINR(potential)} worth checking.`;
  }
  if (confirmed > 0) return `It looks like there is a ${formatINR(confirmed)} math or tax error on this bill.`;
  if (potential > 0) return `There is ${formatINR(potential)} in extra charges or tax worth double-checking.`;
  if (assessment === "unable_to_verify") return "We checked the math, but full tax rules aren't available for this bill type.";
  return "The bill mostly looks fine — just review the highlighted notes below.";
}
