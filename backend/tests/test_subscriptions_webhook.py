import hashlib
import hmac
import json

from app.core.config import settings


def test_unconfigured_checkout_returns_503_never_fakes_payment(client):
    client.post("/api/v1/auth/register", json={
        "email": "billing@example.com",
        "password": "BillingPassword123!",
        "full_name": "Billing Tester",
    })
    res = client.post("/api/v1/subscriptions/checkout", json={"plan_code": "personal"})
    assert res.status_code == 503
    assert "never simulates" in res.json()["detail"].lower()


def test_razorpay_webhook_signature_and_idempotency(client, monkeypatch):
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "whsec_test_secret")
    payload = json.dumps({"event": "subscription.charged", "payload": {}}).encode("utf-8")
    sig = hmac.new(b"whsec_test_secret", payload, hashlib.sha256).hexdigest()

    # Bad signature rejected
    bad = client.post(
        "/api/v1/subscriptions/webhook",
        content=payload,
        headers={"X-Razorpay-Signature": "bad_sig", "X-Razorpay-Event-Id": "evt_1"},
    )
    assert bad.status_code == 400

    # Valid signature accepted once
    ok1 = client.post(
        "/api/v1/subscriptions/webhook",
        content=payload,
        headers={"X-Razorpay-Signature": sig, "X-Razorpay-Event-Id": "evt_1"},
    )
    assert ok1.status_code == 200
    assert ok1.json()["status"] == "processed"

    # Duplicate event id ignored idempotently
    ok2 = client.post(
        "/api/v1/subscriptions/webhook",
        content=payload,
        headers={"X-Razorpay-Signature": sig, "X-Razorpay-Event-Id": "evt_1"},
    )
    assert ok2.status_code == 200
    assert ok2.json()["status"] == "duplicate_ignored"
