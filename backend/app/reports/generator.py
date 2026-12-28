import csv
import io
import json
import zipfile
from typing import Any

from docx import Document as DocxDocument
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.security import utcnow

LEGAL_DISCLAIMER = (
    "DISCLAIMER: TaxLens AI provides informational bill auditing and tax verification assistance based on "
    "available extracted data and cited public regulations. It does not constitute legal, tax, or chartered "
    "accountancy advice, nor does it guarantee refunds or legal outcomes. Always confirm against original "
    "invoices and official Gazette notifications or consult a qualified professional."
)


def _money(val: Any) -> str:
    if val is None:
        return "—"
    return f"INR {float(val):,.2f}"


def build_bill_report_payload(bill, audit, items, findings) -> dict[str, Any]:
    return {
        "brand": "TaxLens AI",
        "tagline": "Upload. Verify. Know What You're Paying For.",
        "report_id": f"TLX-{bill.id[:8].upper()}-V{audit.version if audit else 0}",
        "generated_at_utc": utcnow().isoformat(),
        "bill": {
            "id": bill.id,
            "title": bill.title,
            "category": bill.category,
            "merchant_name": bill.merchant_name,
            "merchant_gstin": bill.merchant_gstin,
            "merchant_address": bill.merchant_address,
            "invoice_number": bill.invoice_number,
            "invoice_date": str(bill.invoice_date) if bill.invoice_date else None,
            "transaction_state": bill.transaction_state,
            "payment_method": bill.payment_method,
            "subtotal": str(bill.subtotal) if bill.subtotal is not None else None,
            "discount_total": str(bill.discount_total) if bill.discount_total is not None else None,
            "taxable_value": str(bill.taxable_value) if bill.taxable_value is not None else None,
            "cgst_total": str(bill.cgst_total) if bill.cgst_total is not None else None,
            "sgst_total": str(bill.sgst_total) if bill.sgst_total is not None else None,
            "utgst_total": str(bill.utgst_total) if bill.utgst_total is not None else None,
            "igst_total": str(bill.igst_total) if bill.igst_total is not None else None,
            "cess_total": str(bill.cess_total) if bill.cess_total is not None else None,
            "service_charge": str(bill.service_charge) if bill.service_charge is not None else None,
            "convenience_fee": str(bill.convenience_fee) if bill.convenience_fee is not None else None,
            "delivery_charge": str(bill.delivery_charge) if bill.delivery_charge is not None else None,
            "packaging_charge": str(bill.packaging_charge) if bill.packaging_charge is not None else None,
            "government_duties": str(bill.government_duties) if bill.government_duties is not None else None,
            "additional_charges": str(bill.additional_charges) if bill.additional_charges is not None else None,
            "rounding_adjustment": str(bill.rounding_adjustment) if bill.rounding_adjustment is not None else None,
            "grand_total": str(bill.grand_total) if bill.grand_total is not None else None,
            "amount_paid": str(bill.amount_paid) if bill.amount_paid is not None else None,
        },
        "items": [
            {
                "name": it.name,
                "quantity": str(it.quantity),
                "unit_price": str(it.unit_price) if it.unit_price is not None else None,
                "hsn_code": it.hsn_code,
                "sac_code": it.sac_code,
                "line_total": str(it.line_total) if it.line_total is not None else None,
            }
            for it in items
        ],
        "audit": {
            "compliance_assessment": audit.compliance_assessment if audit else "not_analyzed",
            "expected_payable": str(audit.expected_payable) if audit and audit.expected_payable is not None else None,
            "actual_tax_total": str(audit.actual_tax_total) if audit and audit.actual_tax_total is not None else None,
            "expected_tax_total": str(audit.expected_tax_total) if audit and audit.expected_tax_total is not None else None,
            "confirmed_discrepancy": str(audit.confirmed_discrepancy) if audit else "0.00",
            "potential_discrepancy": str(audit.potential_discrepancy) if audit else "0.00",
            "evidence_coverage_percent": str(audit.evidence_coverage_percent) if audit else "0.00",
            "category_coverage_status": audit.category_coverage_status if audit else "unknown",
            "ai_mode": audit.ai_mode if audit else "none",
            "summary_en": audit.summary_en if audit else "",
            "recommended_next_steps": audit.recommended_next_steps if audit else [],
            "limitations": audit.limitations if audit else [],
        },
        "findings": [
            {
                "code": f.finding_code,
                "status": f.status,
                "severity": f.severity,
                "title": f.title,
                "explanation_en": f.explanation_en,
                "actual_amount": str(f.actual_amount) if f.actual_amount is not None else None,
                "expected_amount": str(f.expected_amount) if f.expected_amount is not None else None,
                "discrepancy_amount": str(f.discrepancy_amount) if f.discrepancy_amount is not None else None,
                "calculation_steps": f.calculation_steps or [],
                "references": [
                    {
                        "title": ev.source_title,
                        "notification_number": ev.notification_number,
                        "authority": ev.issuing_authority,
                        "official_url": ev.official_url,
                        "status": ev.verification_status,
                    }
                    for ev in (f.evidence or [])
                ],
            }
            for f in findings
        ],
        "disclaimer": LEGAL_DISCLAIMER,
    }


def export_bill_json(payload: dict[str, Any]) -> tuple[bytes, str, str]:
    return (
        json.dumps(payload, indent=2, default=str).encode("utf-8"),
        "application/json",
        f"{payload['report_id']}.json",
    )


def export_bill_csv(payload: dict[str, Any]) -> tuple[bytes, str, str]:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Field / Title", "Status / Code", "Actual", "Expected", "Discrepancy", "Details"])
    b = payload["bill"]
    writer.writerow(["Bill", b["title"], b["category"], b["grand_total"], payload["audit"]["expected_payable"], payload["audit"]["confirmed_discrepancy"], b["merchant_name"] or ""])
    for it in payload["items"]:
        writer.writerow(["Item", it["name"], it["hsn_code"] or it["sac_code"] or "", it["line_total"], "", "", f"Qty {it['quantity']} x {it['unit_price']}"])
    for f in payload["findings"]:
        writer.writerow(["Finding", f["title"], f["status"], f["actual_amount"] or "", f["expected_amount"] or "", f["discrepancy_amount"] or "", f["explanation_en"]])
    return buf.getvalue().encode("utf-8"), "text/csv", f"{payload['report_id']}.csv"


def export_bill_xlsx(payload: dict[str, Any]) -> tuple[bytes, str, str]:
    wb = Workbook()
    ws = wb.active
    ws.title = "Audit Summary"
    ws.append(["TaxLens AI — Bill Audit Report"])
    ws.append(["Report ID", payload["report_id"]])
    ws.append(["Generated (UTC)", payload["generated_at_utc"]])
    ws.append(["Merchant", payload["bill"]["merchant_name"] or "—"])
    ws.append(["GSTIN", payload["bill"]["merchant_gstin"] or "—"])
    ws.append(["Invoice Number", payload["bill"]["invoice_number"] or "—"])
    ws.append(["Invoice Date", payload["bill"]["invoice_date"] or "—"])
    ws.append(["Category", payload["bill"]["category"]])
    ws.append(["Grand Total", payload["bill"]["grand_total"]])
    ws.append(["Expected Payable", payload["audit"]["expected_payable"]])
    ws.append(["Confirmed Discrepancy", payload["audit"]["confirmed_discrepancy"]])
    ws.append(["Potential Discrepancy", payload["audit"]["potential_discrepancy"]])
    ws.append(["Evidence Coverage %", payload["audit"]["evidence_coverage_percent"]])
    ws.append(["Compliance Assessment", payload["audit"]["compliance_assessment"]])
    ws.append([])
    ws.append(["Disclaimer", LEGAL_DISCLAIMER])

    ws_items = wb.create_sheet("Line Items")
    ws_items.append(["Name", "Quantity", "Unit Price", "HSN", "SAC", "Line Total"])
    for it in payload["items"]:
        ws_items.append([it["name"], it["quantity"], it["unit_price"], it["hsn_code"], it["sac_code"], it["line_total"]])

    ws_findings = wb.create_sheet("Findings")
    ws_findings.append(["Code", "Status", "Severity", "Title", "Actual", "Expected", "Discrepancy", "Explanation", "References"])
    for f in payload["findings"]:
        refs = "; ".join(f"{r['title']} ({r['official_url'] or ''})" for r in f["references"])
        ws_findings.append([
            f["code"], f["status"], f["severity"], f["title"],
            f["actual_amount"], f["expected_amount"], f["discrepancy_amount"],
            f["explanation_en"], refs,
        ])

    buf = io.BytesIO()
    wb.save(buf)
    return (
        buf.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        f"{payload['report_id']}.xlsx",
    )


def export_bill_docx(payload: dict[str, Any]) -> tuple[bytes, str, str]:
    doc = DocxDocument()
    doc.add_heading("TaxLens AI — Bill Audit Report", level=0)
    doc.add_paragraph(f"Report ID: {payload['report_id']}  |  Generated: {payload['generated_at_utc']}")
    b = payload["bill"]
    a = payload["audit"]

    doc.add_heading("Transaction & Merchant Summary", level=1)
    for label, val in [
        ("Merchant", b["merchant_name"]),
        ("GSTIN", b["merchant_gstin"]),
        ("Invoice #", b["invoice_number"]),
        ("Invoice Date", b["invoice_date"]),
        ("Category", b["category"]),
        ("State", b["transaction_state"]),
        ("Grand Total", _money(b["grand_total"])),
        ("Expected Payable", _money(a["expected_payable"])),
        ("Confirmed Discrepancy", _money(a["confirmed_discrepancy"])),
        ("Potential Discrepancy", _money(a["potential_discrepancy"])),
        ("Evidence Coverage", f"{a['evidence_coverage_percent']}%"),
        ("Compliance Assessment", a["compliance_assessment"]),
    ]:
        doc.add_paragraph(f"{label}: {val or '—'}")

    if a["summary_en"]:
        doc.add_heading("Summary", level=1)
        doc.add_paragraph(a["summary_en"])

    doc.add_heading("Findings & Official Evidence", level=1)
    for f in payload["findings"]:
        doc.add_heading(f"{f['title']} [{f['status']}]", level=2)
        doc.add_paragraph(f["explanation_en"])
        for ref in f["references"]:
            doc.add_paragraph(f"Reference: {ref['title']} — {ref['notification_number'] or ''} ({ref['official_url'] or ''})")

    if a["limitations"]:
        doc.add_heading("Evidence Limitations", level=1)
        for lim in a["limitations"]:
            doc.add_paragraph(f"• {lim}")

    doc.add_heading("Legal Disclaimer", level=1)
    doc.add_paragraph(LEGAL_DISCLAIMER)

    buf = io.BytesIO()
    doc.save(buf)
    return (
        buf.getvalue(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        f"{payload['report_id']}.docx",
    )


def export_bill_pdf(payload: dict[str, Any]) -> tuple[bytes, str, str]:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F2341")
    emerald = colors.HexColor("#059669")
    slate = colors.HexColor("#475569")

    title_style = ParagraphStyle("TLTitle", parent=styles["Heading1"], textColor=navy, fontSize=18, spaceAfter=4)
    h2_style = ParagraphStyle("TLH2", parent=styles["Heading2"], textColor=navy, fontSize=12, spaceBefore=12, spaceAfter=4)
    small = ParagraphStyle("TLSmall", parent=styles["Normal"], textColor=slate, fontSize=8.5, leading=11)
    body = ParagraphStyle("TLBody", parent=styles["Normal"], fontSize=9.5, leading=13)

    b = payload["bill"]
    a = payload["audit"]
    story = [
        Paragraph("TaxLens AI — Bill Audit Report", title_style),
        Paragraph(f"Report ID: <b>{payload['report_id']}</b> | Generated: {payload['generated_at_utc']} | {payload['tagline']}", small),
        Spacer(1, 10),
    ]

    summary_rows = [
        ["Merchant", b["merchant_name"] or "—", "Grand Total", _money(b["grand_total"])],
        ["GSTIN", b["merchant_gstin"] or "—", "Expected Payable", _money(a["expected_payable"])],
        ["Invoice # / Date", f"{b['invoice_number'] or '—'} / {b['invoice_date'] or '—'}", "Confirmed Discrepancy", _money(a["confirmed_discrepancy"])],
        ["Category / State", f"{b['category']} / {b['transaction_state'] or '—'}", "Potential Discrepancy", _money(a["potential_discrepancy"])],
        ["Assessment", a["compliance_assessment"], "Evidence Coverage", f"{a['evidence_coverage_percent']}%"],
    ]
    tbl = Table(summary_rows, colWidths=[3.3 * cm, 5.4 * cm, 4.0 * cm, 4.5 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tbl)

    if a["summary_en"]:
        story.append(Paragraph("Executive Summary", h2_style))
        story.append(Paragraph(a["summary_en"], body))

    if payload["items"]:
        story.append(Paragraph("Extracted Line Items", h2_style))
        rows = [["Item", "Qty", "Unit Price", "HSN/SAC", "Total"]]
        for it in payload["items"]:
            rows.append([
                it["name"][:45], it["quantity"], _money(it["unit_price"]),
                it["hsn_code"] or it["sac_code"] or "—", _money(it["line_total"]),
            ])
        it_tbl = Table(rows, colWidths=[7.5 * cm, 1.5 * cm, 2.8 * cm, 2.4 * cm, 3.0 * cm])
        it_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(it_tbl)

    story.append(Paragraph("Audit Findings & Supporting Government Evidence", h2_style))
    for f in payload["findings"]:
        color_hex = "#059669" if f["status"] == "verified_correct" else "#B45309" if "review" in f["status"] or "additional" in f["status"] else "#DC2626"
        story.append(
            Paragraph(
                f"<b>{f['title']}</b> — <font color='{color_hex}'>{f['status']}</font>",
                body,
            )
        )
        story.append(Paragraph(f["explanation_en"], small))
        for ref in f["references"]:
            story.append(
                Paragraph(
                    f"Source: {ref['title']} | {ref['notification_number'] or ''} | {ref['official_url'] or ''}",
                    small,
                )
            )
        story.append(Spacer(1, 5))

    if a["limitations"]:
        story.append(Paragraph("Evidence Limitations & Coverage", h2_style))
        for lim in a["limitations"]:
            story.append(Paragraph(f"• {lim}", small))

    story.append(Spacer(1, 10))
    story.append(Paragraph(f"<font color='{emerald.hexval()}'>TaxLens AI Verification Report</font>", small))
    story.append(Paragraph(LEGAL_DISCLAIMER, small))

    doc.build(story)
    return buf.getvalue(), "application/pdf", f"{payload['report_id']}.pdf"


def export_complaint_document(complaint, fmt: str = "pdf", report_payload: dict | None = None) -> tuple[bytes, str, str]:
    filename_base = f"TaxLens-Complaint-{complaint.id[:8].upper()}"
    if fmt == "docx":
        doc = DocxDocument()
        doc.add_heading(complaint.subject, level=1)
        doc.add_paragraph(f"Destination: {complaint.destination} | Portal: {complaint.official_portal_url or '—'}")
        doc.add_paragraph(f"Status: {complaint.status} | Disputed Amount: {_money(complaint.disputed_amount)}")
        doc.add_paragraph("")
        for para in complaint.body_text.split("\n"):
            doc.add_paragraph(para)
        if complaint.checklist_json:
            doc.add_heading("Supporting Document Checklist", level=2)
            for item in complaint.checklist_json:
                doc.add_paragraph(f"[ ] {item}")
        doc.add_heading("Disclaimer", level=2)
        doc.add_paragraph(LEGAL_DISCLAIMER)
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{filename_base}.docx"

    if fmt == "bundle":
        zbuf = io.BytesIO()
        with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
            pdf_bytes, _, pdf_name = export_complaint_document(complaint, fmt="pdf")
            zf.writestr(pdf_name, pdf_bytes)
            zf.writestr(f"{filename_base}.txt", complaint.body_text.encode("utf-8"))
            if report_payload:
                rep_pdf, _, rep_name = export_bill_pdf(report_payload)
                zf.writestr(rep_name, rep_pdf)
                rep_json, _, rep_json_name = export_bill_json(report_payload)
                zf.writestr(rep_json_name, rep_json)
        return zbuf.getvalue(), "application/zip", f"{filename_base}-evidence-bundle.zip"

    # Default PDF
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"<b>{complaint.subject}</b>", styles["Heading2"]),
        Paragraph(f"Destination: {complaint.destination} | Portal: {complaint.official_portal_url or '—'} | Disputed Amount: {_money(complaint.disputed_amount)}", styles["Normal"]),
        Spacer(1, 10),
    ]
    for line in complaint.body_text.split("\n"):
        if line.strip():
            story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), styles["Normal"]))
        else:
            story.append(Spacer(1, 6))
    if complaint.checklist_json:
        story.append(Spacer(1, 10))
        story.append(Paragraph("<b>Supporting Document Checklist</b>", styles["Heading3"]))
        for item in complaint.checklist_json:
            story.append(Paragraph(f"☐ {item}", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(LEGAL_DISCLAIMER, ParagraphStyle("d", parent=styles["Normal"], fontSize=8, textColor=colors.grey)))
    doc.build(story)
    return buf.getvalue(), "application/pdf", f"{filename_base}.pdf"
