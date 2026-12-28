from app.calculations.gstin import compute_gstin_checksum
from tests.conftest import make_synthetic_pdf


def test_full_restaurant_bill_workflow_exports_complaints_compare(client):
    reg = client.post("/api/v1/auth/register", json={
        "email": "workflow@example.com",
        "password": "StrongPassword123!",
        "full_name": "Workflow Tester",
    })
    assert reg.status_code in {201, 409}
    if reg.status_code == 409:
        client.post("/api/v1/auth/login", json={"email": "workflow@example.com", "password": "StrongPassword123!"})

    gstin = "27AAPFU0939F1Z" + compute_gstin_checksum("27AAPFU0939F1Z")
    pdf = make_synthetic_pdf([
        "ROYAL DINE RESTAURANT",
        f"GSTIN: {gstin}",
        "Invoice No: RD-2026-99",
        "Date: 15/11/2026",
        "Paneer Platter 2 500.00 1000.00",
        "Subtotal: Rs. 1000.00",
        "Service Charge: Rs. 100.00",
        "CGST @ 2.5%: Rs. 25.00",
        "SGST @ 2.5%: Rs. 25.00",
        "Grand Total: Rs. 1150.00",
    ])
    up = client.post(
        "/api/v1/bills/upload",
        files={"file": ("royal_dine.pdf", pdf, "application/pdf")},
        data={"auto_analyze": "true", "is_specified_premises": "false"},
    )
    assert up.status_code == 201
    bill_id = up.json()["bill"]["id"]

    # Fetch analyzed bill (BackgroundTasks runs synchronously in Starlette TestClient)
    detail = client.get(f"/api/v1/bills/{bill_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["category"] == "restaurant"
    assert body["latest_audit"] is not None
    assert float(body["latest_audit"]["evidence_coverage_percent"]) < 100.0
    finding_codes = {f["finding_code"] for f in body["latest_audit"]["findings"]}
    assert "SERVICE_CHARGE_REVIEW" in finding_codes
    assert "GSTIN_CHECKSUM_OK" in finding_codes

    # Test all 5 export formats
    for fmt, expected_ct in (
        ("pdf", "application/pdf"),
        ("csv", "text/csv"),
        ("xlsx", "spreadsheetml"),
        ("json", "application/json"),
        ("docx", "wordprocessingml"),
    ):
        rep = client.get(f"/api/v1/bills/{bill_id}/report?fmt={fmt}")
        assert rep.status_code == 200
        assert expected_ct in rep.headers["content-type"]
        assert len(rep.content) > 50

    # Generate complaint & export PDF + ZIP bundle
    comp = client.post("/api/v1/complaints/generate", json={"bill_id": bill_id, "destination": "nch"})
    assert comp.status_code == 201
    cid = comp.json()["id"]
    assert client.get(f"/api/v1/complaints/{cid}/export?fmt=pdf").status_code == 200
    assert client.get(f"/api/v1/complaints/{cid}/export?fmt=bundle").status_code == 200

    # Assistant deterministic query with attached bill
    chat = client.post("/api/v1/assistant/chat", json={"message": "Is this service charge allowed?", "bill_id": bill_id})
    assert chat.status_code == 200
    assert "CCPA" in chat.json()["message"]["content"]

    # Analytics summary reflects real bill
    analytics = client.get("/api/v1/analytics/summary")
    assert analytics.status_code == 200
    assert analytics.json()["total_bills"] >= 1
    assert analytics.json()["total_spending"] >= 1150.0
