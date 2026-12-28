from tests.conftest import make_synthetic_pdf


def test_auth_lifecycle_and_user_isolation(client):
    # User A registers
    r_a = client.post("/api/v1/auth/register", json={
        "email": "alice@example.com",
        "password": "AlicePassword123!",
        "full_name": "Alice Consumer",
        "state": "Maharashtra",
    })
    assert r_a.status_code == 201
    assert r_a.json()["user"]["role"] == "consumer"

    # Non-admin denied admin overview
    assert client.get("/api/v1/admin/overview").status_code == 403

    # Upload bill as Alice
    pdf = make_synthetic_pdf(["ALICE CAFE", "Date: 01/12/2026", "Grand Total: 500.00"])
    up = client.post(
        "/api/v1/bills/upload",
        files={"file": ("alice.pdf", pdf, "application/pdf")},
        data={"auto_analyze": "false"},
    )
    assert up.status_code == 201
    bill_id = up.json()["bill"]["id"]
    doc_url = up.json()["bill"]["documents"][0]["signed_url"]

    # Tampered signed URL must fail
    assert client.get(doc_url + "tampered").status_code == 403

    # Register duplicate upload check
    up_dup = client.post(
        "/api/v1/bills/upload",
        files={"file": ("alice_dup.pdf", pdf, "application/pdf")},
        data={"auto_analyze": "false"},
    )
    assert up_dup.json()["duplicate_detected"] is True

    # Sign out Alice, register Bob, verify Bob CANNOT access Alice's bill
    client.post("/api/v1/auth/logout")
    r_b = client.post("/api/v1/auth/register", json={
        "email": "bob@example.com",
        "password": "BobPassword123!",
        "full_name": "Bob Consumer",
    })
    assert r_b.status_code == 201
    assert client.get(f"/api/v1/bills/{bill_id}").status_code == 404
    assert client.delete(f"/api/v1/bills/{bill_id}").status_code == 404

    # Admin login works & gets privacy-preserving overview
    client.post("/api/v1/auth/logout")
    r_adm = client.post("/api/v1/auth/login", json={
        "email": "admin@example.com",
        "password": "AdminStrongPass123!",
    })
    assert r_adm.status_code == 200
    ov = client.get("/api/v1/admin/overview")
    assert ov.status_code == 200
    assert "strictly restricted" in ov.json()["privacy_notice"]
