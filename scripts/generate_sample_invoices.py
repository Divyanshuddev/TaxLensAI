"""Generate clearly labeled synthetic PDF sample invoices for local QA & testing."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import pymupdf as fitz  # noqa: E402
from app.calculations.gstin import compute_gstin_checksum  # noqa: E402

OUT_DIR = ROOT / "scripts" / "sample_invoices"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def save_pdf(filename: str, lines: list[str]) -> None:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    y = 60
    for ln in lines:
        page.insert_text((48, y), ln, fontsize=11)
        y += 20
    doc.save(OUT_DIR / filename)
    doc.close()


def main() -> None:
    gstin = "27AAPFU0939F1Z" + compute_gstin_checksum("27AAPFU0939F1Z")
    save_pdf("SYNTHETIC_restaurant_service_charge.pdf", [
        "SYNTHETIC SAMPLE - NOT A REAL INVOICE",
        "SPICE GARDEN RESTAURANT",
        f"GSTIN: {gstin}",
        "Invoice No: SYN-REST-2026-01",
        "Date: 15/12/2026",
        "Paneer Tikka Platter 2 400.00 800.00",
        "Dal Makhani 1 600.00 600.00",
        "Fresh Lime Soda 2 100.00 200.00",
        "Subtotal: Rs. 1600.00",
        "Service Charge @ 10%: Rs. 160.00",
        "CGST @ 2.5%: Rs. 40.00",
        "SGST @ 2.5%: Rs. 40.00",
        "Grand Total: Rs. 1840.00",
    ])
    save_pdf("SYNTHETIC_hotel_gst2_post_sep2025.pdf", [
        "SYNTHETIC SAMPLE - NOT A REAL INVOICE",
        "CITY STAY HOTEL",
        f"GSTIN: {gstin}",
        "Invoice No: SYN-HTL-2026-02",
        "Date: 10/11/2026",
        "Standard Room Tariff 996311 1 5000.00 5000.00",
        "Subtotal: Rs. 5000.00",
        "CGST @ 6%: Rs. 300.00",
        "SGST @ 6%: Rs. 300.00",
        "Grand Total: Rs. 5600.00",
    ])
    print(f"Generated synthetic invoices in {OUT_DIR}")


if __name__ == "__main__":
    main()
