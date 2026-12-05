import logging
from typing import Optional

import httpx

from app.core.config import settings
from app.core.exceptions import ExternalTelephonyError

logger = logging.getLogger(__name__)


def clean_phone_number(phone_number: str) -> str:
    cleaned = "".join(ch for ch in (phone_number or "").strip() if ch.isdigit() or ch == "+")
    if not cleaned:
        raise ValueError("Phone number cannot be empty")
    return cleaned


async def initiate_exotel_call(
    to_number: str,
    custom_field: Optional[str] = None,
) -> str:
    account_sid = (settings.exotel_account_sid or "").strip()
    api_key = (settings.exotel_api_key or "").strip()
    api_token = (settings.exotel_api_token or "").strip()
    caller_id = (settings.exotel_caller_id or "").strip()
    app_id = (settings.exotel_app_id or "").strip()
    subdomain = (settings.exotel_subdomain or "api.in.exotel.com").strip()

    missing = [
        name
        for name, value in (
            ("EXOTEL_ACCOUNT_SID", account_sid),
            ("EXOTEL_API_KEY", api_key),
            ("EXOTEL_API_TOKEN", api_token),
            ("EXOTEL_CALLER_ID", caller_id),
            ("EXOTEL_APP_ID", app_id),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing Exotel configuration: {', '.join(missing)}")

    customer_number = clean_phone_number(to_number)
    exo_caller_id = clean_phone_number(caller_id)
    base_url = settings.base_url.rstrip("/")

    form_data = {
        "From": customer_number,
        "CallerId": exo_caller_id,
        "CallType": "trans",
        "Url": f"http://my.exotel.com/{account_sid}/exoml/start_voice/{app_id}",
        "StatusCallback": f"{base_url}/api/v1/webhooks/call/status/exotel",
        "StatusCallbackContentType": "application/json",
        "Record": "true",
    }
    if custom_field:
        # Exotel caps CustomField at 256 characters
        form_data["CustomField"] = custom_field.strip()[:256]

    url = f"https://{subdomain}/v1/Accounts/{account_sid}/Calls/connect.json"
    logger.info("Dialing Exotel outbound call to=%s from=%s", customer_number, exo_caller_id)

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, data=form_data, auth=(api_key, api_token))

    if response.status_code >= 400:
        logger.error("Exotel outbound call failed (%s): %s", response.status_code, response.text)
        raise ExternalTelephonyError(
            f"Exotel outbound call failed with HTTP {response.status_code}: {response.text}"
        )

    payload = response.json()
    call_sid = payload.get("Call", {}).get("Sid")
    if not call_sid:
        raise ExternalTelephonyError(f"Exotel response missing Call.Sid: {payload}")

    return call_sid
