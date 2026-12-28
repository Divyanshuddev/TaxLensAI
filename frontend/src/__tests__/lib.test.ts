import { describe, expect, it } from "vitest";
import { computeGstinChecksum, previewValidateGstin } from "@/lib/gstin";
import { coverageHint, formatINR, statusLabel, verdictHeadline } from "@/lib/format";

describe("GSTIN client helper", () => {
  it("computes and validates official Mod-36 checksum", () => {
    const first14 = "27AAPFU0939F1Z";
    const check = computeGstinChecksum(first14);
    expect(check).toHaveLength(1);
    const ok = previewValidateGstin(first14 + check);
    expect(ok.formatValid).toBe(true);
    expect(ok.checksumValid).toBe(true);
    const badChar = check === "0" ? "1" : "0";
    expect(previewValidateGstin(first14 + badChar).checksumValid).toBe(false);
  });
});

describe("Indian formatting utilities", () => {
  it("formats INR with Indian grouping", () => {
    expect(formatINR(125000.5)).toContain("1,25,000.50");
    expect(formatINR(null)).toBe("—");
  });

  it("maps plain-language finding statuses and verdict headlines", () => {
    expect(statusLabel("confirmed_calculation_error")).toBe("Overcharge / Math Error");
    expect(statusLabel("unable_to_verify")).toBe("Can't Confirm Yet");
    expect(verdictHeadline("verified_clean", 0, 0)).toContain("looks right");
    expect(verdictHeadline("discrepancies_found", 100, 50)).toContain("100.00");
    expect(coverageHint(85)).toContain("most details");
  });
});
