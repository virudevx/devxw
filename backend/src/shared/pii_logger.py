"""PII-safe structured logging utility for Yojana Saathi Lambdas.

Masks Aadhaar numbers, phone numbers, emails, bank account numbers, JWTs,
and sensitive JSON fields before writing structured JSON logs to CloudWatch.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional

# Regexes for common Indian PII & credentials in free-text log strings
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
_BANK_ACCT_RE = re.compile(r"\b\d{9,18}\b")
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+", re.IGNORECASE)

SENSITIVE_KEYS = {
    "aadhaar",
    "aadhaar_number",
    "uid",
    "full_name",
    "student_name",
    "father_name",
    "mother_name",
    "guardian_name",
    "email",
    "mobile",
    "phone",
    "date_of_birth",
    "dob",
    "bank_account_number",
    "account_number",
    "account_holder_name",
    "ifsc_code",
    "address",
    "authorization",
    "token",
    "id_token",
    "access_token",
    "password",
    "otp",
    "captcha",
    "image_base64",
}


def redact_text(value: str) -> str:
    """Redact common PII patterns from a string."""
    masked = _BEARER_RE.sub(r"\1[REDACTED-JWT]", value)
    masked = _AADHAAR_RE.sub("[REDACTED-AADHAAR]", masked)
    masked = _EMAIL_RE.sub("[REDACTED-EMAIL]", masked)
    masked = _PHONE_RE.sub("[REDACTED-PHONE]", masked)
    masked = _BANK_ACCT_RE.sub("[REDACTED-DIGITS]", masked)
    return masked


def sanitize_value(data: Any, key_hint: Optional[str] = None) -> Any:
    """Recursively redact sensitive keys and PII strings in arbitrary structures."""
    if key_hint and key_hint.lower() in SENSITIVE_KEYS:
        return "[REDACTED]"

    if isinstance(data, dict):
        return {k: sanitize_value(v, key_hint=str(k)) for k, v in data.items()}
    if isinstance(data, list):
        return [sanitize_value(item) for item in data]
    if isinstance(data, tuple):
        return [sanitize_value(item) for item in data]
    if isinstance(data, str):
        return redact_text(data)
    return data


def pseudonymize_user_id(user_id: Optional[str]) -> Optional[str]:
    """Return a short one-way hash prefix for correlating logs without storing raw IDs."""
    if not user_id:
        return None
    digest = hashlib.sha256(user_id.encode("utf-8")).hexdigest()
    return f"usr_{digest[:12]}"


class PiiSafeLogger:
    """Structured JSON logger that guarantees PII is scrubbed prior to emission."""

    def __init__(self, name: str = "yojana-saathi") -> None:
        self._logger = logging.getLogger(name)
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

    def log(
        self,
        level: str,
        event: str,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
        **extra: Any,
    ) -> Dict[str, Any]:
        record: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level.upper(),
            "event": redact_text(event),
            "user_ref": pseudonymize_user_id(user_id),
            "request_id": request_id,
            "details": sanitize_value(extra),
        }
        serialized = json.dumps(record, ensure_ascii=False, default=str)
        lvl = getattr(logging, level.upper(), logging.INFO)
        self._logger.log(lvl, serialized)
        return record

    def info(self, event: str, **kwargs: Any) -> Dict[str, Any]:
        return self.log("INFO", event, **kwargs)

    def warning(self, event: str, **kwargs: Any) -> Dict[str, Any]:
        return self.log("WARNING", event, **kwargs)

    def error(self, event: str, **kwargs: Any) -> Dict[str, Any]:
        return self.log("ERROR", event, **kwargs)


def get_logger(name: str = "yojana-saathi") -> PiiSafeLogger:
    """Factory returning a PII-safe structured logger."""
    return PiiSafeLogger(name)
