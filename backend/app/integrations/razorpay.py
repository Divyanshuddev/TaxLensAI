import hashlib
import hmac
from typing import Any

import httpx

from app.core.config import settings


def is_razorpay_configured() -> bool:
    return bool(settings.razorpay_key_id and settings.razorpay_key_secret)


async def create_razorpay_order(amount_inr: int, receipt: str, notes: dict[str, str]) -> dict[str, Any]:
    if not is_razorpay_configured():
        raise RuntimeError("Razorpay credentials are not configured on this server.")
    url = "https://api.razorpay.com/v1/orders"
    payload = {
        "amount": amount_inr * 100,  # paise
        "currency": "INR",
        "receipt": receipt[:40],
        "notes": notes,
    }
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            url,
            json=payload,
            auth=(settings.razorpay_key_id or "", settings.razorpay_key_secret or ""),
        )
        resp.raise_for_status()
        return resp.json()


def verify_payment_signature(order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_key_secret:
        return False
    msg = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(settings.razorpay_key_secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(raw_body: bytes, signature_header: str) -> bool:
    if not settings.razorpay_webhook_secret:
        return False
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)
