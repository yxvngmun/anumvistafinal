"""
WhatsApp Integration — Pluggable Adapter Pattern
=================================================
Supports multiple providers: Meta Business API, Twilio, or custom.
Configure via environment variables. No provider-specific code is required
until you plug in your API credentials.

Environment variables:
  WHATSAPP_PROVIDER    = "meta" | "twilio" | "custom" (default: not set = disabled)
  WHATSAPP_API_KEY     = your API key / access token
  WHATSAPP_API_SECRET  = secondary secret (Twilio auth token, etc.)
  WHATSAPP_FROM_NUMBER = sender phone number (with country code, e.g. +923001234567)
  WHATSAPP_API_URL     = (optional) custom API endpoint URL

For Meta Business API:
  WHATSAPP_PROVIDER=meta
  WHATSAPP_API_KEY=<Meta access token>
  WHATSAPP_PHONE_NUMBER_ID=<Phone number ID from Meta dashboard>
  WHATSAPP_RECEIPT_TEMPLATE=maintenance_receipt
  WHATSAPP_TEMPLATE_LANGUAGE=en

For Twilio:
  WHATSAPP_PROVIDER=twilio
  WHATSAPP_API_KEY=<Twilio Account SID>
  WHATSAPP_API_SECRET=<Twilio Auth Token>
  WHATSAPP_FROM_NUMBER=+14155238886

For custom:
  WHATSAPP_PROVIDER=custom
  WHATSAPP_API_URL=https://your-custom-api.com/send
  WHATSAPP_API_KEY=<your key>
"""

import os
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

_MONTH = re.compile(r"(?<!\d)(\d{4})-(0[1-9]|1[0-2])(?!\d)")
RECEIPT_TEMPLATE = os.getenv("WHATSAPP_RECEIPT_TEMPLATE", "maintenance_receipt")
TEMPLATE_LANGUAGE = os.getenv("WHATSAPP_TEMPLATE_LANGUAGE", "en")


class PhoneNumberError(ValueError):
    pass


def normalize_whatsapp_phone(raw: str) -> str:
    """Return digits with a country code, or raise if the length is not usable."""
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = "92" + digits[1:]
    elif len(digits) == 10 and digits.startswith("3"):
        digits = "92" + digits
    if len(digits) < 11 or len(digits) > 15:
        raise PhoneNumberError("Phone number must be 11 to 15 digits including the country code")
    return digits


def receipt_months(notes: Optional[str], when: Optional[datetime]) -> list[str]:
    """Months a receipt covers, taken from its note, then from the receipt date."""
    head = (notes or "").split("(", 1)[0]
    found: list[str] = []
    for year, month in _MONTH.findall(head):
        label = f"{year}-{month}"
        if label not in found:
            found.append(label)
    if found:
        return found
    if when is not None:
        return [f"{when.year}-{when.month:02d}"]
    return []


def _pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_receipt_pdf(fields: dict) -> bytes:
    """A one-page receipt PDF. It does not include a staff login link."""
    lines = [
        ("ANUM VISTA WELFARE ASSOCIATION", 16),
        ("Maintenance receipt", 12),
        ("", 11),
        (f"Resident: {fields['resident_name']}", 12),
        (f"Flat: {fields['flat']}", 12),
        (f"Receipt: {fields['receipt']}", 12),
        (f"Amount: PKR {fields['amount']}", 12),
        (f"Date: {fields['payment_date']}", 12),
        (f"Months: {fields['months']}", 12),
        (f"Payment: {fields['payment_mode']}", 12),
        ("", 11),
        ("Anum Vista Welfare Association", 11),
    ]
    ops = ["BT", "/F1 16 Tf", "50 780 Td"]
    first = True
    for text, size in lines:
        if not first:
            ops.append("0 -22 Td")
        ops.append(f"/F1 {size} Tf")
        ops.append(f"({_pdf_text(text)}) Tj")
        first = False
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()
    return bytes(out)


@dataclass
class WhatsAppMessage:
    to: str  # phone number with country code
    body: str
    occupant_id: Optional[int] = None


@dataclass
class SendResult:
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


class WhatsAppAdapter(ABC):
    """Base adapter — implement send_message for your provider."""

    @abstractmethod
    def send_message(self, msg: WhatsAppMessage) -> SendResult:
        ...

    def send_bulk(self, messages: list[WhatsAppMessage]) -> list[SendResult]:
        """Default bulk: sequential sends. Override for batch APIs."""
        return [self.send_message(m) for m in messages]


class MetaWhatsAppAdapter(WhatsAppAdapter):
    """Meta (Facebook) Cloud API adapter."""

    def __init__(self):
        self.access_token = os.getenv("WHATSAPP_API_KEY", "")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        self.api_version = os.getenv("WHATSAPP_META_API_VERSION", "v17.0")
        self.base_url = f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/messages"

    def send_message(self, msg: WhatsAppMessage) -> SendResult:
        try:
            import requests
            resp = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "messaging_product": "whatsapp",
                    "to": msg.to.replace("+", "").replace(" ", "").replace("-", ""),
                    "type": "text",
                    "text": {"body": msg.body},
                },
                timeout=30,
            )
            data = resp.json()
            if resp.status_code == 200 and "messages" in data:
                return SendResult(success=True, message_id=data["messages"][0].get("id"))
            return SendResult(success=False, error=data.get("error", {}).get("message", str(data)))
        except Exception as e:
            logger.exception("Meta WhatsApp send failed")
            return SendResult(success=False, error=str(e))

    def _ready(self) -> Optional[str]:
        if not self.access_token or not self.phone_number_id:
            return "WhatsApp token is not set yet. Add WHATSAPP_API_KEY and WHATSAPP_PHONE_NUMBER_ID."
        return None

    def upload_pdf(self, pdf_bytes: bytes, filename: str) -> SendResult:
        missing = self._ready()
        if missing:
            return SendResult(success=False, error=missing)
        try:
            import requests
            resp = requests.post(
                f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/media",
                headers={"Authorization": f"Bearer {self.access_token}"},
                data={"messaging_product": "whatsapp", "type": "application/pdf"},
                files={"file": (filename, pdf_bytes, "application/pdf")},
                timeout=30,
            )
            data = resp.json()
            if resp.status_code == 200 and data.get("id"):
                return SendResult(success=True, message_id=str(data["id"]))
            return SendResult(success=False, error=data.get("error", {}).get("message", str(data)))
        except Exception as e:
            logger.exception("Meta WhatsApp media upload failed")
            return SendResult(success=False, error=str(e))

    def send_receipt_template(self, to: str, media_id: str, filename: str, params: dict) -> SendResult:
        missing = self._ready()
        if missing:
            return SendResult(success=False, error=missing)
        try:
            import requests
            resp = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "template",
                    "template": {
                        "name": RECEIPT_TEMPLATE,
                        "language": {"code": TEMPLATE_LANGUAGE},
                        "components": [
                            {
                                "type": "header",
                                "parameters": [
                                    {
                                        "type": "document",
                                        "document": {"id": media_id, "filename": filename},
                                    }
                                ],
                            },
                            {
                                "type": "body",
                                "parameters": [
                                    {"type": "text", "parameter_name": name, "text": value}
                                    for name, value in params.items()
                                ],
                            },
                        ],
                    },
                },
                timeout=30,
            )
            data = resp.json()
            if resp.status_code == 200 and "messages" in data:
                return SendResult(success=True, message_id=data["messages"][0].get("id"))
            return SendResult(success=False, error=data.get("error", {}).get("message", str(data)))
        except Exception as e:
            logger.exception("Meta WhatsApp receipt send failed")
            return SendResult(success=False, error=str(e))


class TwilioWhatsAppAdapter(WhatsAppAdapter):
    """Twilio WhatsApp adapter."""

    def __init__(self):
        self.account_sid = os.getenv("WHATSAPP_API_KEY", "")
        self.auth_token = os.getenv("WHATSAPP_API_SECRET", "")
        self.from_number = os.getenv("WHATSAPP_FROM_NUMBER", "")

    def send_message(self, msg: WhatsAppMessage) -> SendResult:
        try:
            import requests
            url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
            resp = requests.post(
                url,
                auth=(self.account_sid, self.auth_token),
                data={
                    "From": f"whatsapp:{self.from_number}",
                    "To": f"whatsapp:{msg.to}",
                    "Body": msg.body,
                },
                timeout=30,
            )
            data = resp.json()
            if resp.status_code in (200, 201):
                return SendResult(success=True, message_id=data.get("sid"))
            return SendResult(success=False, error=data.get("message", str(data)))
        except Exception as e:
            logger.exception("Twilio WhatsApp send failed")
            return SendResult(success=False, error=str(e))


class CustomWhatsAppAdapter(WhatsAppAdapter):
    """Generic HTTP adapter — POST JSON to a custom endpoint."""

    def __init__(self):
        self.api_url = os.getenv("WHATSAPP_API_URL", "")
        self.api_key = os.getenv("WHATSAPP_API_KEY", "")

    def send_message(self, msg: WhatsAppMessage) -> SendResult:
        try:
            import requests
            resp = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"to": msg.to, "message": msg.body},
                timeout=30,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                return SendResult(success=True, message_id=data.get("id") or data.get("message_id"))
            return SendResult(success=False, error=f"HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.exception("Custom WhatsApp send failed")
            return SendResult(success=False, error=str(e))


class DisabledAdapter(WhatsAppAdapter):
    """Stub when no provider is configured."""

    def send_message(self, msg: WhatsAppMessage) -> SendResult:
        return SendResult(success=False, error="WhatsApp not configured. Set WHATSAPP_PROVIDER in .env")


def get_adapter() -> WhatsAppAdapter:
    """Factory: returns the correct adapter based on WHATSAPP_PROVIDER env var."""
    provider = os.getenv("WHATSAPP_PROVIDER", "").lower().strip()
    if provider == "meta":
        return MetaWhatsAppAdapter()
    elif provider == "twilio":
        return TwilioWhatsAppAdapter()
    elif provider == "custom":
        return CustomWhatsAppAdapter()
    else:
        return DisabledAdapter()


def is_configured() -> bool:
    provider = os.getenv("WHATSAPP_PROVIDER", "").strip()
    return provider in ("meta", "twilio", "custom")


def get_provider_name() -> Optional[str]:
    provider = os.getenv("WHATSAPP_PROVIDER", "").strip()
    return provider if provider else None


def deliver_receipt_pdf(to: str, pdf_bytes: bytes, filename: str, params: dict) -> SendResult:
    """Upload the receipt and send the approved template. Tokens are read from the environment."""
    adapter = get_adapter()
    if not isinstance(adapter, MetaWhatsAppAdapter):
        return SendResult(
            success=False,
            error="Receipt PDFs are sent with the Meta template. Set WHATSAPP_PROVIDER=meta.",
        )
    uploaded = adapter.upload_pdf(pdf_bytes, filename)
    if not uploaded.success or not uploaded.message_id:
        return uploaded
    return adapter.send_receipt_template(to, uploaded.message_id, filename, params)
