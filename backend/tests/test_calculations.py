from decimal import Decimal

from app.calculations.engine import calculate_gst_lines, verify_invoice_arithmetic
from app.schemas.tax import GstCalculateRequest, GstLineInput


def test_gst_exclusive_intra_state():
    res = calculate_gst_lines(
        GstCalculateRequest(
            items=[GstLineInput(name="Laptop Service", quantity=Decimal("1"), unit_price=Decimal("1000.00"), gst_rate_percent=Decimal("18"))],
            is_inter_state=False,
        )
    )
    assert res.subtotal_taxable == Decimal("1000.00")
    assert res.cgst_total == Decimal("90.00")
    assert res.sgst_total == Decimal("90.00")
    assert res.igst_total == Decimal("0.00")
    assert res.grand_total == Decimal("1180.00")
    assert res.has_manual_rates is True


def test_gst_inclusive_decomposition_mobile_recharge():
    # Prepaid recharge ₹299 inclusive of 18% GST => 253.39 + 22.81 + 22.81 = 299.01 (rounded)
    res = calculate_gst_lines(
        GstCalculateRequest(
            items=[GstLineInput(name="Mobile Recharge", unit_price=Decimal("299"), gst_rate_percent=Decimal("18"), is_tax_inclusive=True, rate_source="government_rule", rule_code="GST-TELECOM-18-2017")],
            round_total=True,
        )
    )
    assert res.subtotal_taxable == Decimal("253.39")
    assert res.grand_total == Decimal("299.00")
    assert res.has_manual_rates is False


def test_gst_inter_state_utgst_and_cess():
    igst_res = calculate_gst_lines(
        GstCalculateRequest(
            items=[GstLineInput(name="Beverage", quantity=Decimal("2"), unit_price=Decimal("500"), discount_amount=Decimal("100"), gst_rate_percent=Decimal("28"), cess_rate_percent=Decimal("12"))],
            is_inter_state=True,
        )
    )
    assert igst_res.subtotal_taxable == Decimal("900.00")
    assert igst_res.igst_total == Decimal("252.00")
    assert igst_res.cess_total == Decimal("108.00")
    assert igst_res.grand_total == Decimal("1260.00")

    ut_res = calculate_gst_lines(
        GstCalculateRequest(
            items=[GstLineInput(name="Food", unit_price=Decimal("1000"), gst_rate_percent=Decimal("5"))],
            is_inter_state=False,
            is_union_territory=True,
        )
    )
    assert ut_res.cgst_total == Decimal("25.00")
    assert ut_res.utgst_total == Decimal("25.00")
    assert ut_res.sgst_total == Decimal("0.00")


def test_arithmetic_reconciliation_catches_error():
    recon = verify_invoice_arithmetic(
        items_sum=Decimal("2000"),
        discount_total=Decimal("0"),
        taxable_value=Decimal("2000"),
        tax_total=Decimal("100"),
        service_charge=Decimal("0"),
        convenience_fee=Decimal("0"),
        delivery_charge=Decimal("0"),
        packaging_charge=Decimal("0"),
        government_duties=Decimal("0"),
        additional_charges=Decimal("0"),
        rounding_adjustment=Decimal("0"),
        grand_total=Decimal("2250"),
    )
    assert recon["matches"] is False
    assert recon["difference"] == Decimal("150.00")
