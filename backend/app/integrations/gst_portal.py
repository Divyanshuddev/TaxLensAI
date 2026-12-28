from typing import Any

import httpx

from app.core.config import settings
from app.core.security import is_safe_external_url

OFFICIAL_SEARCH_URL = "https://services.gst.gov.in/services/searchtp"


async def verify_gstin_live(gstin: str) -> dict[str, Any]:
    """
    Authorized GSP / GSTIN verification adapter.
    NEVER scrapes or bypasses CAPTCHAs on gst.gov.in.
    When unconfigured, explicitly reports registration_unavailable with the official link.
    """
    if settings.gstin_api_provider == "none" or not settings.gstin_api_key or not settings.gstin_api_base_url:
        return {
            "available": False,
            "provider": None,
            "status": "registration_unavailable",
            "message": (
                "Live GSTIN registry verification requires an authorized GSP API key "
                "(GSTIN_API_PROVIDER, GSTIN_API_BASE_URL, GSTIN_API_KEY). "
                "TaxLens AI never bypasses the GST Portal CAPTCHA."
            ),
            "official_url": OFFICIAL_SEARCH_URL,
        }

    base = settings.gstin_api_base_url.rstrip("/")
    if not is_safe_external_url(base):
        return {
            "available": False,
            "provider": settings.gstin_api_provider,
            "status": "registration_unavailable",
            "message": "Configured GSTIN API URL rejected by SSRF security check.",
            "official_url": OFFICIAL_SEARCH_URL,
        }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{base}/search",
                params={"gstin": gstin},
                headers={"Authorization": f"Bearer {settings.gstin_api_key}"},
            )
            resp.raise_for_status()
            data = resp.json()
        return {
            "available": True,
            "provider": settings.gstin_api_provider,
            "status": "registration_verified",
            "legal_name": data.get("legal_name") or data.get("lgnm"),
            "registration_status": data.get("status") or data.get("sts"),
            "raw": data,
            "official_url": OFFICIAL_SEARCH_URL,
        }
    except Exception as exc:
        return {
            "available": False,
            "provider": settings.gstin_api_provider,
            "status": "registration_unavailable",
            "message": f"Authorized GSTIN API lookup failed ({type(exc).__name__}).",
            "official_url": OFFICIAL_SEARCH_URL,
        }
