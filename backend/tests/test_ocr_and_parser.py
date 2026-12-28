from app.calculations.gstin import compute_gstin_checksum
from app.ocr.parser import parse_invoice_text
from app.ocr.pipeline import check_malicious_payload, detect_magic_mime, extract_document
from tests.conftest import make_synthetic_pdf


def test_magic_byte_and_malicious_payload_checks():
    assert detect_magic_mime(b"%PDF-1.7\n1 0 obj", "bill.pdf") == "application/pdf"
    assert detect_magic_mime(b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00", "fake.pdf") is None
    assert check_malicious_payload(b"%PDF-1.7 /JavaScript (alert(1))", "application/pdf") is not None


def test_extract_and_parse_synthetic_restaurant_pdf():
    gstin = "27AAPFU0939F1Z" + compute_gstin_checksum("27AAPFU0939F1Z")
    pdf_bytes = make_synthetic_pdf([
        "SPICE GARDEN RESTAURANT",
        f"GSTIN: {gstin}",
        "Invoice No: SG-2026-104",
        "Date: 12/12/2026",
        "Paneer Tikka 2 400.00 800.00",
        "Dal Makhani 1 600.00 600.00",
        "Subtotal: Rs. 1400.00",
        "Service Charge @ 10%: Rs. 140.00",
        "CGST @ 2.5%: Rs. 35.00",
        "SGST @ 2.5%: Rs. 35.00",
        "Grand Total: Rs. 1610.00",
    ])
    ext = extract_document(pdf_bytes, "application/pdf")
    assert ext.ocr_engine_used == "pymupdf"
    parsed = parse_invoice_text(ext.full_text, ext.blocks)
    assert parsed["merchant_gstin"] == gstin
    assert parsed["invoice_date"] == "2026-12-12"
    assert parsed["grand_total"] == "1610.00"
    assert parsed["service_charge"] == "140.00"
    assert parsed["cgst_total"] == "35.00"
    assert len(parsed["items"]) >= 2
