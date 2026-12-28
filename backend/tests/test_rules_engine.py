from datetime import date
from decimal import Decimal

from app.core.database import SessionLocal
from app.rules.engine import find_applicable_rules


def test_hotel_gst2_effective_date_cutover():
    with SessionLocal() as db:
        pre = find_applicable_rules(db, category="hotel", invoice_date=date(2025, 8, 10), context={"unit_price": 5000})
        pre_rates = [r.tax_rate_percent for r in pre["matched"]]
        assert Decimal("12") in pre_rates

        post = find_applicable_rules(db, category="hotel", invoice_date=date(2025, 10, 10), context={"unit_price": 5000})
        post_rates = [r.tax_rate_percent for r in post["matched"]]
        assert Decimal("5") in post_rates
        assert Decimal("12") not in post_rates


def test_restaurant_specified_premises_conditions():
    with SessionLocal() as db:
        std = find_applicable_rules(db, category="restaurant", invoice_date=date(2026, 6, 1), context={"is_specified_premises": False}, rule_types=("gst_rate",))
        assert [r.tax_rate_percent for r in std["matched"]] == [Decimal("5")]

        spec = find_applicable_rules(db, category="restaurant", invoice_date=date(2026, 6, 1), context={"is_specified_premises": True}, rule_types=("gst_rate",))
        assert [r.tax_rate_percent for r in spec["matched"]] == [Decimal("18")]


def test_hospital_room_rent_rule():
    with SessionLocal() as db:
        low_room = find_applicable_rules(db, category="hospital", invoice_date=date(2026, 1, 15), context={"item_type": "room_rent", "unit_price": 4000})
        assert any(r.code == "GST-HOSPITAL-EXEMPT-2017" for r in low_room["matched"])
        assert not any(r.code == "GST-HOSPITAL-ROOM-GT5000-2022" for r in low_room["matched"])

        high_room = find_applicable_rules(db, category="hospital", invoice_date=date(2026, 1, 15), context={"item_type": "room_rent", "unit_price": 8000})
        assert any(r.code == "GST-HOSPITAL-ROOM-GT5000-2022" for r in high_room["matched"])
