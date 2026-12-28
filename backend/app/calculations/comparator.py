from decimal import Decimal
from typing import Any

from app.calculations.engine import ZERO, q2, to_decimal


def compare_bill_records(bills: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Compare 2+ bills deterministically: totals, unit prices, effective tax %, new/increased fees,
    billing period awareness, and potential duplicate payments.
    """
    summaries: list[dict[str, Any]] = []
    item_matrix: dict[str, list[dict[str, Any]]] = {}
    fee_keys = (
        ("service_charge", "Service Charge"),
        ("convenience_fee", "Convenience Fee"),
        ("delivery_charge", "Delivery Charge"),
        ("packaging_charge", "Packaging Charge"),
        ("government_duties", "Government Duties"),
        ("additional_charges", "Additional Charges"),
    )

    for b in bills:
        taxable = to_decimal(b.get("taxable_value") or b.get("subtotal"), ZERO)
        tax_total = q2(
            to_decimal(b.get("cgst_total"), ZERO)
            + to_decimal(b.get("sgst_total"), ZERO)
            + to_decimal(b.get("utgst_total"), ZERO)
            + to_decimal(b.get("igst_total"), ZERO)
            + to_decimal(b.get("cess_total"), ZERO)
        )
        eff_rate = (
            q2(tax_total * Decimal("100") / taxable) if taxable > ZERO else None
        )
        summaries.append(
            {
                "id": b["id"],
                "title": b["title"],
                "merchant_name": b.get("merchant_name"),
                "category": b.get("category"),
                "invoice_date": str(b["invoice_date"]) if b.get("invoice_date") else None,
                "billing_period_start": str(b["billing_period_start"]) if b.get("billing_period_start") else None,
                "billing_period_end": str(b["billing_period_end"]) if b.get("billing_period_end") else None,
                "transaction_state": b.get("transaction_state"),
                "subtotal": str(q2(to_decimal(b.get("subtotal"), ZERO))),
                "taxable_value": str(q2(taxable)),
                "tax_total": str(tax_total),
                "effective_tax_percent": str(eff_rate) if eff_rate is not None else None,
                "grand_total": str(q2(to_decimal(b.get("grand_total"), ZERO))),
                "fees": {key: str(q2(to_decimal(b.get(key), ZERO))) for key, _ in fee_keys},
            }
        )
        for item in b.get("items", []):
            norm_name = " ".join(item["name"].lower().split())
            item_matrix.setdefault(norm_name, []).append(
                {
                    "bill_id": b["id"],
                    "invoice_date": str(b["invoice_date"]) if b.get("invoice_date") else None,
                    "display_name": item["name"],
                    "quantity": str(to_decimal(item.get("quantity"), Decimal("1"))),
                    "unit_price": str(q2(to_decimal(item.get("unit_price"), ZERO))) if item.get("unit_price") is not None else None,
                    "line_total": str(q2(to_decimal(item.get("line_total"), ZERO))) if item.get("line_total") is not None else None,
                    "gst_rate": str(item["declared_gst_rate"]) if item.get("declared_gst_rate") is not None else None,
                }
            )

    alerts: list[dict[str, Any]] = []
    # Chronological comparisons
    ordered = sorted(summaries, key=lambda x: x["invoice_date"] or "")
    for i in range(1, len(ordered)):
        prev, curr = ordered[i - 1], ordered[i]
        prev_total = to_decimal(prev["grand_total"])
        curr_total = to_decimal(curr["grand_total"])
        if prev_total > ZERO:
            delta = q2(curr_total - prev_total)
            pct = q2(delta * Decimal("100") / prev_total)
            if abs(pct) >= Decimal("15"):
                direction = "increased" if delta > ZERO else "decreased"
                alerts.append(
                    {
                        "type": "total_change",
                        "severity": "medium" if delta > ZERO else "info",
                        "message": f"Grand total {direction} by ₹{abs(delta)} ({abs(pct)}%) from '{prev['title']}' to '{curr['title']}'. Check billing period, quantity, and location differences.",
                    }
                )
        for key, label in fee_keys:
            pv = to_decimal(prev["fees"][key])
            cv = to_decimal(curr["fees"][key])
            if pv == ZERO and cv > ZERO:
                alerts.append(
                    {
                        "type": "new_fee",
                        "severity": "medium",
                        "message": f"New {label} of ₹{cv} appeared in '{curr['title']}' (absent in '{prev['title']}').",
                    }
                )
            elif cv > pv > ZERO:
                alerts.append(
                    {
                        "type": "increased_fee",
                        "severity": "low",
                        "message": f"{label} increased from ₹{pv} to ₹{cv} (+₹{q2(cv - pv)}).",
                    }
                )
        if prev["effective_tax_percent"] and curr["effective_tax_percent"]:
            pr = to_decimal(prev["effective_tax_percent"])
            cr = to_decimal(curr["effective_tax_percent"])
            if abs(cr - pr) >= Decimal("1.0"):
                alerts.append(
                    {
                        "type": "tax_rate_change",
                        "severity": "medium",
                        "message": f"Effective tax percentage shifted from {pr}% to {cr}% between '{prev['title']}' and '{curr['title']}'. Verify date-effective rules (e.g., GST 2.0 effective 22 Sep 2025) or premises/HSN changes.",
                    }
                )

    # Duplicate payment hint
    seen_sig: dict[tuple[str, str, str], str] = {}
    for s in summaries:
        sig = ((s["merchant_name"] or "").lower().strip(), s["invoice_date"] or "", s["grand_total"])
        if sig[0] and sig[2] != "0.00" and sig in seen_sig:
            alerts.append(
                {
                    "type": "potential_duplicate_payment",
                    "severity": "high",
                    "message": f"Potential duplicate payment: '{s['title']}' shares the same merchant, date, and amount (₹{s['grand_total']}) as another selected bill.",
                }
            )
        seen_sig[sig] = s["id"]

    # Item price comparisons where an item appears in >= 2 bills
    price_comparisons: list[dict[str, Any]] = []
    for norm_name, entries in item_matrix.items():
        if len(entries) >= 2:
            prices = [to_decimal(e["unit_price"]) for e in entries if e["unit_price"] is not None]
            spread = q2(max(prices) - min(prices)) if prices else ZERO
            price_comparisons.append(
                {
                    "item_name": entries[0]["display_name"],
                    "key": norm_name,
                    "occurrences": entries,
                    "unit_price_spread": str(spread),
                }
            )

    notes = [
        "Comparisons account for displayed values; always review quantity, billing period length, state/place of supply, and applicable effective dates before drawing conclusions."
    ]
    states = {s["transaction_state"] for s in summaries if s["transaction_state"]}
    if len(states) > 1:
        notes.append(f"Bills span multiple jurisdictions ({', '.join(sorted(states))}); local duties or VAT/SGST rules may differ.")

    return {
        "bills": summaries,
        "item_comparisons": price_comparisons,
        "alerts": alerts,
        "notes": notes,
    }
