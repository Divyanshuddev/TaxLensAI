from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.calculations.engine import to_decimal
from app.models.knowledge import GovernmentRule, RuleCondition
from app.schemas.audit import TaxRuleMatch


def _eval_condition(cond: RuleCondition, context: dict[str, Any]) -> bool | None:
    """
    Evaluate a single rule condition against transaction context.
    Returns True/False if context supplies the field, or None if missing/unknown.
    """
    key = cond.condition_key
    if key not in context or context[key] is None:
        return None
    actual = context[key]
    expected = cond.value_json
    op = cond.operator

    if op == "eq":
        if isinstance(expected, bool):
            return bool(actual) is expected
        return str(actual).lower() == str(expected).lower()
    if op == "neq":
        return str(actual).lower() != str(expected).lower()
    if op in {"gt", "gte", "lt", "lte"}:
        a = to_decimal(actual)
        e = to_decimal(expected)
        if op == "gt":
            return a > e
        if op == "gte":
            return a >= e
        if op == "lt":
            return a < e
        return a <= e
    if op == "in" and isinstance(expected, list):
        return any(str(actual).lower() == str(x).lower() for x in expected)
    if op == "contains":
        return str(expected).lower() in str(actual).lower()
    return None


def _rule_to_match(rule: GovernmentRule) -> TaxRuleMatch:
    return TaxRuleMatch(
        rule_id=rule.id,
        code=rule.code,
        title=rule.title,
        notification_number=rule.notification_number,
        issuing_authority=rule.issuing_authority,
        official_url=rule.official_url,
        effective_start_date=rule.effective_start_date.isoformat(),
        effective_end_date=rule.effective_end_date.isoformat() if rule.effective_end_date else None,
        rule_type=rule.rule_type,
        tax_rate_percent=Decimal(str(rule.tax_rate_percent)) if rule.tax_rate_percent is not None else None,
        cess_rate_percent=Decimal(str(rule.cess_rate_percent)) if rule.cess_rate_percent is not None else None,
        conditions_text=rule.conditions_text,
        exceptions_text=rule.exceptions_text,
        supersession_status=rule.supersession_status,
        summary_en=rule.summary_en,
        summary_hi=rule.summary_hi,
    )


def find_applicable_rules(
    db: Session,
    category: str,
    invoice_date: date | None = None,
    state_code: str | None = None,
    hsn_sac_code: str | None = None,
    context: dict[str, Any] | None = None,
    rule_types: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """
    Deterministic, effective-date-aware, versioned rules lookup.
    Never invents rates when no rule matches or when conditions are unknown.
    Detects conflicting active rules and surfaces superseded references as warnings.
    """
    tx_date = invoice_date or date.today()
    ctx = context or {}

    stmt = select(GovernmentRule).where(
        GovernmentRule.is_active.is_(True),
        GovernmentRule.review_status == "approved",
        GovernmentRule.category == category,
    )
    if rule_types:
        stmt = stmt.where(GovernmentRule.rule_type.in_(rule_types))

    candidates = list(db.scalars(stmt).all())

    matched: list[TaxRuleMatch] = []
    ambiguous: list[TaxRuleMatch] = []
    superseded_seen: list[str] = []
    notes: list[str] = []

    if invoice_date is None:
        notes.append(
            "Invoice date was missing; current date was used for rule lookup. Confirm transaction date before treating tax rate checks as definitive."
        )

    for rule in candidates:
        # Jurisdiction / state check
        if rule.state_code and state_code and rule.state_code != state_code:
            continue
        if rule.state_code and not state_code:
            ambiguous.append(_rule_to_match(rule))
            continue

        # Effective date window
        if rule.effective_start_date > tx_date:
            continue
        if rule.effective_end_date and rule.effective_end_date < tx_date:
            continue

        if rule.supersession_status == "superseded" and (
            rule.effective_end_date is None or rule.effective_end_date < tx_date
        ):
            superseded_seen.append(rule.code)
            continue

        # Optional HSN/SAC prefix match (when provided)
        if hsn_sac_code and rule.hsn_sac_prefixes:
            prefix_match = any(hsn_sac_code.startswith(p) for p in rule.hsn_sac_prefixes)
            if not prefix_match:
                continue

        # Structured conditions evaluation
        conds = rule.conditions or []
        results = [_eval_condition(c, ctx) for c in conds]
        if any(r is False for r in results):
            continue
        if any(r is None for r in results):
            ambiguous.append(_rule_to_match(rule))
            continue

        matched.append(_rule_to_match(rule))

    # Conflict check among matched GST rate rules with distinct rates
    rate_rules = [m for m in matched if m.rule_type in {"gst_rate", "exemption"} and m.tax_rate_percent is not None]
    distinct_rates = {m.tax_rate_percent for m in rate_rules}
    conflicts: list[str] = []
    if len(distinct_rates) > 1:
        conflicts.append(
            f"Multiple active rules apply with conflicting tax rates ({', '.join(str(r) + '%' for r in sorted(distinct_rates))}): "
            f"{', '.join(m.code for m in rate_rules)}. Manual or professional review required."
        )

    return {
        "matched": matched,
        "ambiguous": ambiguous,
        "conflicts": conflicts,
        "superseded_seen": superseded_seen,
        "notes": notes,
        "effective_date_used": tx_date.isoformat(),
    }
