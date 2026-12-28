from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from app.schemas.tax import GstCalculateRequest, GstCalculateResponse, GstLineResult

ENGINE_VERSION = "1.0.0"
ZERO = Decimal("0.00")
ONE_HUNDRED = Decimal("100")

ROUNDING_MODES = {
    "ROUND_HALF_UP": ROUND_HALF_UP,
    "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
}


def to_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    if value is None or value == "":
        return default
    if isinstance(value, Decimal):
        return value
    try:
        cleaned = str(value).replace(",", "").replace("₹", "").strip()
        return Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return default


def q2(value: Decimal, rounding_mode: str = "ROUND_HALF_UP") -> Decimal:
    mode = ROUNDING_MODES.get(rounding_mode, ROUND_HALF_UP)
    return value.quantize(Decimal("0.01"), rounding=mode)


def calculate_gst_lines(req: GstCalculateRequest) -> GstCalculateResponse:
    rounding_mode = req.rounding_mode if req.rounding_mode in ROUNDING_MODES else "ROUND_HALF_UP"
    results: list[GstLineResult] = []

    subtotal_taxable = ZERO
    discount_total = ZERO
    cgst_total = ZERO
    sgst_total = ZERO
    utgst_total = ZERO
    igst_total = ZERO
    cess_total = ZERO
    has_manual_rates = False

    for line in req.items:
        steps: list[dict[str, Any]] = []
        qty = to_decimal(line.quantity, Decimal("1"))
        unit_price = to_decimal(line.unit_price, ZERO)
        discount = to_decimal(line.discount_amount, ZERO)
        gst_rate = to_decimal(line.gst_rate_percent, ZERO)
        cess_rate = to_decimal(line.cess_rate_percent, ZERO)

        if line.rate_source != "government_rule":
            has_manual_rates = True

        gross = q2(qty * unit_price, rounding_mode)
        after_discount = max(ZERO, q2(gross - discount, rounding_mode))
        combined_rate = gst_rate + cess_rate

        steps.append({"step": "gross", "formula": f"{qty} × {unit_price}", "value": str(gross)})
        if discount > ZERO:
            steps.append({"step": "discount", "formula": f"{gross} - {discount}", "value": str(after_discount)})

        if line.is_tax_inclusive and combined_rate > ZERO:
            divisor = Decimal("1") + (combined_rate / ONE_HUNDRED)
            taxable = q2(after_discount / divisor, rounding_mode)
            steps.append(
                {
                    "step": "tax_inclusive_base",
                    "formula": f"{after_discount} / (1 + {combined_rate}/100)",
                    "value": str(taxable),
                }
            )
        else:
            taxable = after_discount
            steps.append({"step": "taxable_value", "formula": "tax-exclusive base", "value": str(taxable)})

        total_gst_raw = taxable * gst_rate / ONE_HUNDRED
        cess_amount = q2(taxable * cess_rate / ONE_HUNDRED, rounding_mode)

        cgst = ZERO
        sgst = ZERO
        utgst = ZERO
        igst = ZERO

        if req.is_inter_state:
            igst = q2(total_gst_raw, rounding_mode)
            steps.append(
                {
                    "step": "igst",
                    "formula": f"{taxable} × {gst_rate}%",
                    "value": str(igst),
                }
            )
        else:
            half_rate = gst_rate / Decimal("2")
            cgst = q2(taxable * half_rate / ONE_HUNDRED, rounding_mode)
            other_half = q2(taxable * half_rate / ONE_HUNDRED, rounding_mode)
            if req.is_union_territory:
                utgst = other_half
                steps.append(
                    {
                        "step": "cgst_utgst",
                        "formula": f"{taxable} × {half_rate}% each (CGST + UTGST)",
                        "value": f"{cgst} + {utgst}",
                    }
                )
            else:
                sgst = other_half
                steps.append(
                    {
                        "step": "cgst_sgst",
                        "formula": f"{taxable} × {half_rate}% each (CGST + SGST)",
                        "value": f"{cgst} + {sgst}",
                    }
                )

        if cess_rate > ZERO:
            steps.append(
                {
                    "step": "cess",
                    "formula": f"{taxable} × {cess_rate}%",
                    "value": str(cess_amount),
                }
            )

        total_tax = q2(cgst + sgst + utgst + igst + cess_amount, rounding_mode)
        line_total = q2(taxable + total_tax, rounding_mode)

        steps.append({"step": "line_total", "formula": f"{taxable} + {total_tax}", "value": str(line_total)})

        subtotal_taxable += taxable
        discount_total += discount
        cgst_total += cgst
        sgst_total += sgst
        utgst_total += utgst
        igst_total += igst
        cess_total += cess_amount

        results.append(
            GstLineResult(
                name=line.name,
                gross_amount=gross,
                discount_amount=discount,
                taxable_value=taxable,
                gst_rate_percent=gst_rate,
                cess_rate_percent=cess_rate,
                cgst_amount=cgst,
                sgst_amount=sgst,
                utgst_amount=utgst,
                igst_amount=igst,
                cess_amount=cess_amount,
                total_tax=total_tax,
                line_total=line_total,
                rate_source=line.rate_source,
                rule_code=line.rule_code,
                steps=steps,
            )
        )

    total_tax = q2(cgst_total + sgst_total + utgst_total + igst_total + cess_total, rounding_mode)
    unrounded_total = q2(subtotal_taxable + total_tax, rounding_mode)

    if req.round_total:
        mode = ROUNDING_MODES.get(rounding_mode, ROUND_HALF_UP)
        grand_total = unrounded_total.quantize(Decimal("1"), rounding=mode).quantize(Decimal("0.01"))
        rounding_adjustment = q2(grand_total - unrounded_total, rounding_mode)
    else:
        grand_total = unrounded_total
        rounding_adjustment = ZERO

    return GstCalculateResponse(
        items=results,
        subtotal_taxable=q2(subtotal_taxable, rounding_mode),
        discount_total=q2(discount_total, rounding_mode),
        cgst_total=q2(cgst_total, rounding_mode),
        sgst_total=q2(sgst_total, rounding_mode),
        utgst_total=q2(utgst_total, rounding_mode),
        igst_total=q2(igst_total, rounding_mode),
        cess_total=q2(cess_total, rounding_mode),
        total_tax=total_tax,
        unrounded_total=unrounded_total,
        rounding_adjustment=rounding_adjustment,
        grand_total=grand_total,
        rounding_mode=rounding_mode,
        is_inter_state=req.is_inter_state,
        is_union_territory=req.is_union_territory,
        has_manual_rates=has_manual_rates,
        engine_version=ENGINE_VERSION,
    )


def verify_invoice_arithmetic(
    items_sum: Decimal,
    discount_total: Decimal,
    taxable_value: Decimal | None,
    tax_total: Decimal,
    service_charge: Decimal,
    convenience_fee: Decimal,
    delivery_charge: Decimal,
    packaging_charge: Decimal,
    government_duties: Decimal,
    additional_charges: Decimal,
    rounding_adjustment: Decimal,
    grand_total: Decimal | None,
    is_tax_inclusive: bool = False,
) -> dict[str, Any]:
    """Deterministically reconcile invoice components against the stated grand total."""
    base = taxable_value if taxable_value is not None else max(ZERO, q2(items_sum - discount_total))
    extras = q2(
        service_charge
        + convenience_fee
        + delivery_charge
        + packaging_charge
        + government_duties
        + additional_charges
    )
    if is_tax_inclusive:
        # When items_sum is already tax-inclusive, base is the inclusive sum minus discount
        expected_unrounded = q2(base + extras)
    else:
        expected_unrounded = q2(base + tax_total + extras)
    expected_with_rounding = q2(expected_unrounded + rounding_adjustment)
    diff = q2(grand_total - expected_with_rounding) if grand_total is not None else None
    return {
        "base": base,
        "extras": extras,
        "tax_total": q2(tax_total),
        "expected_unrounded": expected_unrounded,
        "expected_with_rounding": expected_with_rounding,
        "stated_grand_total": q2(grand_total) if grand_total is not None else None,
        "difference": diff,
        "matches": abs(diff) <= Decimal("1.00") if diff is not None else None,
        "rounding_within_tolerance": abs(diff) <= Decimal("1.00") if diff is not None else None,
    }
