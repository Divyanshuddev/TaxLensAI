import re

from app.schemas.common import INDIAN_STATES_AND_UTS
from app.schemas.tax import GstinResponse

CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z][A-Z0-9][0-9A-Z]$")
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")

PAN_ENTITY_TYPES = {
    "P": "Individual / Sole Proprietor",
    "C": "Company",
    "H": "Hindu Undivided Family (HUF)",
    "F": "Firm / LLP",
    "A": "Association of Persons (AOP)",
    "T": "Trust",
    "B": "Body of Individuals (BOI)",
    "L": "Local Authority",
    "J": "Artificial Juridical Person",
    "G": "Government",
}


def compute_gstin_checksum(first_14: str) -> str:
    """Official Indian GSTIN Mod-36 weighted checksum algorithm."""
    total_sum = 0
    for idx, ch in enumerate(first_14.upper()):
        val = CHARSET.index(ch)
        multiplier = 1 if idx % 2 == 0 else 2
        product = val * multiplier
        total_sum += (product // 36) + (product % 36)
    check_index = (36 - (total_sum % 36)) % 36
    return CHARSET[check_index]


def validate_gstin_structure(raw_gstin: str) -> GstinResponse:
    """
    Validate GSTIN format, state code, PAN structure, and Mod-36 checksum.
    Explicitly NEVER claims live registration is active without an authorized registry lookup.
    """
    gstin = re.sub(r"\s+", "", raw_gstin.upper())
    errors: list[str] = []

    if len(gstin) != 15:
        errors.append(f"GSTIN must be exactly 15 characters (got {len(gstin)}).")
        return GstinResponse(
            gstin=gstin,
            format_valid=False,
            checksum_valid=False,
            pan_valid=False,
            verification_status="invalid_gstin",
            status_label="Invalid GSTIN",
            explanation="The supplied identifier does not match the mandatory 15-character GSTIN length.",
            errors=errors,
        )

    format_valid = bool(GSTIN_REGEX.match(gstin))
    state_code = gstin[:2]
    state_name = INDIAN_STATES_AND_UTS.get(state_code)
    pan = gstin[2:12]
    pan_valid = bool(PAN_REGEX.match(pan))
    entity_type = PAN_ENTITY_TYPES.get(pan[3]) if pan_valid else None
    entity_num = gstin[12]

    if not state_name:
        errors.append(f"Unrecognized GST state/UT code '{state_code}'.")
        format_valid = False
    if not pan_valid:
        errors.append("Positions 3–12 do not match a valid PAN structure.")
    if gstin[13] != "Z":
        errors.append(f"Position 14 is normally 'Z' (found '{gstin[13]}').")
    if not format_valid and not errors:
        errors.append("GSTIN characters do not conform to the official 15-character pattern.")

    expected_checksum: str | None = None
    checksum_valid = False
    if all(ch in CHARSET for ch in gstin[:14]):
        expected_checksum = compute_gstin_checksum(gstin[:14])
        checksum_valid = gstin[14] == expected_checksum
        if not checksum_valid:
            errors.append(
                f"Checksum mismatch: expected '{expected_checksum}' as 15th character, got '{gstin[14]}'."
            )

    if not format_valid or not checksum_valid:
        status = "invalid_gstin"
        label = "Invalid GSTIN"
        explanation = (
            "Structure or Mod-36 checksum verification failed. This may be an OCR typo or an invalid GSTIN."
        )
    else:
        status = "checksum_valid_unverified_registration"
        label = "Checksum Valid — Registration Unverified"
        explanation = (
            "Format, state code, PAN structure, and Mod-36 checksum are valid. "
            "This does NOT prove the GSTIN is actively registered or belongs to this merchant. "
            "Verify live status on the official GST Portal or configure an authorized GSP API."
        )

    return GstinResponse(
        gstin=gstin,
        format_valid=format_valid,
        checksum_valid=checksum_valid,
        expected_checksum=expected_checksum,
        provided_checksum=gstin[14],
        state_code=state_code if state_name else state_code,
        state_name=state_name,
        pan_extracted=pan if len(pan) == 10 else None,
        pan_valid=pan_valid,
        entity_type_hint=entity_type,
        registration_entity_number=entity_num,
        verification_status=status,
        status_label=label,
        explanation=explanation,
        errors=errors,
    )
