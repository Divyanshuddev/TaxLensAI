from app.calculations.gstin import compute_gstin_checksum, validate_gstin_structure


def test_valid_gstin_checksum_never_claims_active_registration():
    first14 = "27AAPFU0939F1Z"
    valid_gstin = first14 + compute_gstin_checksum(first14)
    res = validate_gstin_structure(valid_gstin)
    assert res.format_valid is True
    assert res.checksum_valid is True
    assert res.state_code == "27"
    assert res.state_name == "Maharashtra"
    assert res.pan_extracted == "AAPFU0939F"
    assert res.verification_status == "checksum_valid_unverified_registration"
    assert "does NOT prove" in res.explanation


def test_invalid_gstin_checksum_and_length():
    first14 = "27AAPFU0939F1Z"
    expected = compute_gstin_checksum(first14)
    wrong = "0" if expected != "0" else "1"
    res = validate_gstin_structure(first14 + wrong)
    assert res.format_valid is True
    assert res.checksum_valid is False
    assert res.verification_status == "invalid_gstin"

    short = validate_gstin_structure("27AAPFU")
    assert short.format_valid is False
    assert short.checksum_valid is False
