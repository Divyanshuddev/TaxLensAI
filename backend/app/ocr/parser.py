import re
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.calculations.engine import q2, to_decimal
from app.ocr.pipeline import TextBlock
from app.schemas.common import INDIAN_STATES_AND_UTS

GSTIN_SEARCH = re.compile(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z][A-Z0-9][0-9A-Z])\b")
INVOICE_NO_SEARCH = re.compile(
    r"(?:invoice|inv|bill|receipt|order)\s*(?:no|number|#|id)?\s*[:\-#]?\s*([A-Z0-9][A-Z0-9/\-]{2,32})",
    re.IGNORECASE,
)
DATE_SEARCH = re.compile(
    r"\b(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}|\d{4}[/\-]\d{2}[/\-]\d{2}|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*[\s,]+\d{4})\b",
    re.IGNORECASE,
)
AMOUNT_TOKEN = r"(?:Rs\.?|INR|₹)?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})|[0-9]+(?:\.[0-9]{1,2})?)"

FIELD_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("grand_total", re.compile(rf"(?:grand\s*total|net\s*payable|amount\s*payable|total\s*payable|total\s*amount|bill\s*total|payable\s*amount)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("amount_paid", re.compile(rf"(?:amount\s*paid|paid\s*amount|received)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("subtotal", re.compile(rf"(?:sub\s*[\-]?\s*total|item\s*total|food\s*total)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("taxable_value", re.compile(rf"(?:taxable\s*value|taxable\s*amount|assessable\s*value)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("discount_total", re.compile(rf"(?:discount|less\s*discount|promo)\s*[:\-]?\s*-?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("cgst_total", re.compile(rf"CGST(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("sgst_total", re.compile(rf"SGST(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("utgst_total", re.compile(rf"UTGST(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("igst_total", re.compile(rf"IGST(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("cess_total", re.compile(rf"(?:compensation\s*)?cess(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("service_charge", re.compile(rf"(?:service\s*charge|staff\s*contribution|experience\s*charge|s\.?\s*charge)(?:\s*@?\s*\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("convenience_fee", re.compile(rf"(?:convenience\s*fee|platform\s*fee|handling\s*fee|processing\s*fee)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("delivery_charge", re.compile(rf"(?:delivery\s*(?:charge|fee)|shipping\s*(?:charge|fee))\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("packaging_charge", re.compile(rf"(?:packaging\s*(?:charge|fee)|packing\s*charge|carry\s*bag)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("government_duties", re.compile(rf"(?:electricity\s*duty|govt\.?\s*duty|government\s*duty|stamp\s*duty|municipal\s*tax)\s*[:\-]?\s*{AMOUNT_TOKEN}", re.IGNORECASE)),
    ("rounding_adjustment", re.compile(rf"(?:round\s*(?:off|ing)(?:\s*adj(?:ustment)?)?)\s*[:\-]?\s*([+\-]?\s*{AMOUNT_TOKEN})", re.IGNORECASE)),
]

LINE_ITEM_RE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9\s&\-\(\)/.,']{2,60}?)\s+"
    r"(?:(?P<hsn>\d{4,8})\s+)?"
    r"(?P<qty>\d+(?:\.\d+)?)\s*"
    r"(?:x|X|\*)?\s*"
    r"(?:₹|Rs\.?|INR)?\s*(?P<rate>\d+(?:,\d{2,3})*(?:\.\d{1,2})?)\s+"
    r"(?:₹|Rs\.?|INR)?\s*(?P<total>\d+(?:,\d{2,3})*(?:\.\d{1,2})?)$"
)

SKIP_ITEM_WORDS = (
    "subtotal", "sub total", "total", "cgst", "sgst", "utgst", "igst", "cess",
    "service charge", "discount", "round off", "rounding", "invoice", "gstin",
    "delivery", "packaging", "convenience", "platform fee", "thank you", "taxable",
)

PAYMENT_RE = re.compile(r"\b(UPI|Credit Card|Debit Card|Cash|Net Banking|Wallet|Card|NEFT|RTGS|IMPS)\b", re.IGNORECASE)
HSN_RE = re.compile(r"\b(?:HSN|SAC)\s*[:\-]?\s*(\d{4,8})\b", re.IGNORECASE)


def parse_indian_date(raw: str) -> str | None:
    cleaned = raw.strip().replace(",", "")
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%y", "%d-%m-%y", "%d %b %Y", "%d %B %Y"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            if 2000 <= dt.year <= 2035:
                return dt.date().isoformat()
        except ValueError:
            continue
    return None


def _find_block(blocks: list[TextBlock], needle: str) -> TextBlock | None:
    low = needle.lower()
    for blk in blocks:
        if low in blk.text.lower():
            return blk
    return None


def parse_invoice_text(text: str, blocks: list[TextBlock] | None = None) -> dict[str, Any]:
    """
    Deterministic invoice parser that extracts Indian bill fields with confidence scores
    and bounding boxes. Never invents missing fields.
    """
    blocks = blocks or []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    fields: dict[str, dict[str, Any]] = {}

    def record(name: str, orig: str, val: str, conf: float, blk: TextBlock | None = None) -> None:
        fields[name] = {
            "field_name": name,
            "original_text": orig,
            "normalized_value": val,
            "confidence": round(conf, 4),
            "page_number": blk.page_number if blk else 1,
            "bbox": blk.bbox if blk else None,
            "extraction_method": "deterministic_parser",
            "needs_confirmation": conf < 0.72,
        }

    # Merchant name heuristic: first substantive line without metadata labels
    for ln in lines[:6]:
        low = ln.lower()
        if any(skip in low for skip in ("tax invoice", "invoice", "gstin", "cash memo", "receipt", "bill of supply", "original for")):
            continue
        if len(ln) >= 3 and re.search(r"[A-Za-z]{2,}", ln):
            blk = _find_block(blocks, ln)
            record("merchant_name", ln, ln.strip(), 0.76, blk)
            break

    # GSTIN
    gst_match = GSTIN_SEARCH.search(text.upper())
    if gst_match:
        gst = gst_match.group(1)
        blk = _find_block(blocks, gst)
        record("merchant_gstin", gst, gst, 0.92, blk)
        state_name = INDIAN_STATES_AND_UTS.get(gst[:2])
        if state_name:
            record("transaction_state", gst[:2], state_name, 0.80, blk)

    # Invoice number
    for ln in lines:
        m = INVOICE_NO_SEARCH.search(ln)
        if m:
            inv = m.group(1).strip()
            if inv.lower() not in {"date", "gst", "total", "copy"} and any(ch.isdigit() for ch in inv):
                blk = _find_block(blocks, inv)
                record("invoice_number", ln, inv, 0.82, blk)
                break

    # Invoice date
    for ln in lines:
        if "dob" in ln.lower() or "expiry" in ln.lower():
            continue
        m = DATE_SEARCH.search(ln)
        if m:
            iso = parse_indian_date(m.group(1))
            if iso:
                blk = _find_block(blocks, m.group(1))
                record("invoice_date", ln, iso, 0.84, blk)
                break

    # Payment method
    pm = PAYMENT_RE.search(text)
    if pm:
        val = pm.group(1).title()
        blk = _find_block(blocks, pm.group(1))
        record("payment_method", pm.group(0), val, 0.78, blk)

    # Tax-inclusive indicator
    is_inclusive = bool(
        re.search(r"(inclusive\s+of\s+all\s+taxes|incl\.?\s*of\s*gst|tax\s*inclusive|mrp\s*incl)", text, re.IGNORECASE)
    )

    # Financial amounts (accumulate repeated CGST/SGST lines if multi-rate slab lines exist)
    accumulated: dict[str, Decimal] = {}
    for field_name, pattern in FIELD_PATTERNS:
        matches = list(pattern.finditer(text))
        if not matches:
            continue
        if field_name in {"cgst_total", "sgst_total", "utgst_total", "igst_total", "cess_total"}:
            total = Decimal("0.00")
            raw_parts = []
            for m in matches:
                amt = to_decimal(m.group(1))
                total += amt
                raw_parts.append(m.group(0).strip())
            blk = _find_block(blocks, matches[0].group(0).strip()[:20])
            accumulated[field_name] = q2(total)
            record(field_name, " | ".join(raw_parts), str(q2(total)), 0.85, blk)
        elif field_name == "rounding_adjustment":
            m = matches[-1]
            raw_signed = m.group(1).replace("₹", "").replace("Rs.", "").replace("INR", "").replace(" ", "")
            amt = q2(to_decimal(raw_signed))
            blk = _find_block(blocks, m.group(0).strip()[:20])
            record(field_name, m.group(0).strip(), str(amt), 0.78, blk)
        else:
            m = matches[-1]
            amt = q2(to_decimal(m.group(1)))
            blk = _find_block(blocks, m.group(0).strip()[:20])
            record(field_name, m.group(0).strip(), str(amt), 0.83, blk)

    # Fallback: standalone "Total" line if grand_total was not caught
    if "grand_total" not in fields:
        for ln in reversed(lines):
            if re.search(r"^(?:total|amount)\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([0-9,]+\.[0-9]{2})\b", ln, re.IGNORECASE):
                m = re.search(r"([0-9,]+\.[0-9]{2})", ln)
                if m:
                    amt = q2(to_decimal(m.group(1)))
                    blk = _find_block(blocks, ln)
                    record("grand_total", ln, str(amt), 0.68, blk)
                    break

    # Line items extraction
    items: list[dict[str, Any]] = []
    default_hsn = None
    hsn_m = HSN_RE.search(text)
    if hsn_m:
        default_hsn = hsn_m.group(1)

    for ln in lines:
        low = ln.lower()
        if any(skip in low for skip in SKIP_ITEM_WORDS):
            continue
        m = LINE_ITEM_RE.match(ln)
        if not m:
            continue
        name = m.group("name").strip()
        qty = to_decimal(m.group("qty"), Decimal("1"))
        rate = q2(to_decimal(m.group("rate")))
        total = q2(to_decimal(m.group("total")))
        # Skip nonsensical matches (e.g. phone numbers or dates)
        if qty <= 0 or qty > 10000 or total <= 0:
            continue
        hsn_or_sac = m.group("hsn") or None
        is_sac = bool(hsn_or_sac and hsn_or_sac.startswith("99"))
        blk = _find_block(blocks, name)
        item_type = "room_rent" if "room" in name.lower() or "ward" in name.lower() else "goods_or_service"
        items.append(
            {
                "name": name,
                "item_type": item_type,
                "quantity": qty,
                "unit_price": rate,
                "mrp": None,
                "discount_amount": Decimal("0.00"),
                "taxable_value": total,
                "hsn_code": None if is_sac else (hsn_or_sac or (default_hsn if default_hsn and not default_hsn.startswith("99") else None)),
                "sac_code": hsn_or_sac if is_sac else (default_hsn if default_hsn and default_hsn.startswith("99") else None),
                "declared_gst_rate": None,
                "line_total": total,
                "confidence": 0.72 if abs(qty * rate - total) <= Decimal("1.00") else 0.52,
                "page_number": blk.page_number if blk else 1,
                "bbox": blk.bbox if blk else None,
            }
        )

    # Infer state from address/text if missing
    if "transaction_state" not in fields:
        lower_text = text.lower()
        for code, state in INDIAN_STATES_AND_UTS.items():
            if "(Old)" in state:
                continue
            if state.lower() in lower_text:
                blk = _find_block(blocks, state)
                record("transaction_state", state, state, 0.70, blk)
                break

    missing_fields = [
        req for req in ("merchant_name", "merchant_gstin", "invoice_number", "invoice_date", "grand_total")
        if req not in fields
    ]
    low_confidence = [k for k, v in fields.items() if v["needs_confirmation"]]

    # Flatten numeric/string outputs cleanly without inventing values
    parsed: dict[str, Any] = {
        "fields": list(fields.values()),
        "items": items,
        "is_tax_inclusive": is_inclusive,
        "missing_fields": missing_fields,
        "low_confidence_fields": low_confidence,
    }
    for k, v in fields.items():
        parsed[k] = v["normalized_value"]
    return parsed
