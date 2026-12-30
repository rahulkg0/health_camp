import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple
import httpx

from app.core.config import settings


class OtpProviderNotConfiguredError(Exception):
    pass


class OtpDeliveryError(Exception):
    pass


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check_and_record(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.monotonic()
        q = self._hits[key]
        cutoff = now - window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= max_requests:
            return False
        q.append(now)
        return True

    def reset(self) -> None:
        self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp_code: str, phone_number: str) -> str:
    msg = f"{phone_number}:{otp_code}".encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def verify_otp_hash(otp_code: str, phone_number: str, expected_hash: str) -> bool:
    candidate = hash_otp(otp_code, phone_number)
    return hmac.compare_digest(candidate, expected_hash)


def check_otp_provider_status() -> Tuple[bool, str, Optional[str]]:
    provider = settings.OTP_PROVIDER.strip().lower()
    if provider == "none" or not provider:
        return (
            False,
            "none",
            "No SMS or verified communication provider is configured (OTP_PROVIDER=none). "
            "Configure Twilio, WhatsApp Cloud API, or a custom SMS webhook in .env to enable parent OTP verification.",
        )
    if provider == "twilio":
        if not (settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER):
            return (False, "twilio", "Twilio OTP provider selected but TWILIO_ACCOUNT_SID/AUTH_TOKEN/FROM_NUMBER are missing.")
        return (True, "twilio", None)
    if provider == "whatsapp_cloud":
        if not (settings.WHATSAPP_ENABLED and settings.WHATSAPP_PHONE_NUMBER_ID and settings.WHATSAPP_ACCESS_TOKEN):
            return (False, "whatsapp_cloud", "WhatsApp Cloud OTP selected but WHATSAPP_ENABLED/PHONE_NUMBER_ID/ACCESS_TOKEN are missing.")
        return (True, "whatsapp_cloud", None)
    if provider == "webhook":
        if not settings.OTP_WEBHOOK_URL:
            return (False, "webhook", "Webhook OTP provider selected but OTP_WEBHOOK_URL is missing.")
        return (True, "webhook", None)
    return (False, provider, f"Unsupported OTP_PROVIDER '{provider}'.")


def send_otp(phone_number: str, otp_code: str, school_name: str) -> str:
    configured, provider, reason = check_otp_provider_status()
    if not configured:
        raise OtpProviderNotConfiguredError(reason or "OTP provider is not configured.")

    message_text = (
        f"{school_name}: Your verification code to access the confidential Student Health Camp Report is "
        f"{otp_code}. Valid for {settings.OTP_TTL_SECONDS // 60} minutes. Do not share this code."
    )

    try:
        with httpx.Client(timeout=15.0) as client:
            if provider == "twilio":
                url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
                resp = client.post(
                    url,
                    auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                    data={"To": phone_number, "From": settings.TWILIO_FROM_NUMBER, "Body": message_text},
                )
                if resp.status_code >= 400:
                    raise OtpDeliveryError(f"Twilio error ({resp.status_code}): {resp.text[:200]}")
                return "twilio"

            if provider == "whatsapp_cloud":
                digits = "".join(ch for ch in phone_number if ch.isdigit())
                url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}", "Content-Type": "application/json"},
                    json={
                        "messaging_product": "whatsapp",
                        "to": digits,
                        "type": "text",
                        "text": {"body": message_text},
                    },
                )
                if resp.status_code >= 400:
                    raise OtpDeliveryError(f"WhatsApp Cloud OTP error ({resp.status_code}): {resp.text[:200]}")
                return "whatsapp_cloud"

            if provider == "webhook":
                headers = {"Content-Type": "application/json"}
                if settings.OTP_WEBHOOK_SECRET:
                    headers["X-Webhook-Secret"] = settings.OTP_WEBHOOK_SECRET
                resp = client.post(
                    settings.OTP_WEBHOOK_URL,
                    headers=headers,
                    json={"to": phone_number, "otp": otp_code, "message": message_text},
                )
                if resp.status_code >= 400:
                    raise OtpDeliveryError(f"OTP webhook error ({resp.status_code}): {resp.text[:200]}")
                return "webhook"
    except OtpDeliveryError:
        raise
    except Exception as exc:
        raise OtpDeliveryError(f"Failed to deliver OTP via {provider}: {str(exc)}")

    raise OtpProviderNotConfiguredError("OTP provider not configured.")
