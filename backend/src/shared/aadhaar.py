"""Ephemeral in-memory Aadhaar processing and strict zero-persistence sanitizer.

HARD RULES enforced here:
1. Aadhaar images are processed strictly in memory and NEVER written to S3 or disk.
2. Full 12-digit Aadhaar numbers are NEVER stored in DynamoDB or logs.
3. Only user-confirmed derived fields (name, DOB, gender, state, district, pincode)
   may be persisted to the student's vault.
"""

from __future__ import annotations

import base64
import re
from typing import Any, Dict, Optional

# Matches 12-digit Aadhaar numbers with optional spaces or hyphens
AADHAAR_NUMBER_REGEX = re.compile(r"\b(?:\d{4}[\s-]?\d{4}[\s-]?\d{4})\b")

ALLOWED_AADHAAR_DERIVED_FIELDS = {
    "full_name",
    "date_of_birth",
    "gender",
    "care_of",
    "state",
    "district",
    "pincode",
}


def redact_aadhaar_numbers(text: str) -> str:
    """Replace any 12-digit Aadhaar-like sequence with a redacted placeholder."""
    return AADHAAR_NUMBER_REGEX.sub("[REDACTED-AADHAAR]", text)


def sanitize_derived_aadhaar_fields(fields: Dict[str, Any]) -> Dict[str, Any]:
    """Keep only allow-listed derived fields and scrub any accidental Aadhaar numbers.

    Raises ValueError if forbidden storage keys (image, s3_key, full_number) are passed
    for persistence.
    """
    forbidden_keys = {"aadhaar_number", "uid", "image_base64", "s3_key", "raw_image"}
    present_forbidden = forbidden_keys.intersection(fields.keys())
    if present_forbidden:
        raise ValueError(
            f"Forbidden Aadhaar keys cannot be persisted: {sorted(present_forbidden)}"
        )

    sanitized: Dict[str, Any] = {}
    for key in ALLOWED_AADHAAR_DERIVED_FIELDS:
        val = fields.get(key)
        if val is not None:
            text_val = redact_aadhaar_numbers(str(val).strip())
            if text_val:
                sanitized[key] = text_val
    return sanitized


def extract_aadhaar_in_memory(
    image_base64: Optional[str] = None,
    ocr_text_override: Optional[str] = None,
    bedrock_client: Any = None,
) -> Dict[str, Any]:
    """Extract derived demographic fields from an Aadhaar image strictly in memory.

    The image buffer is decoded in RAM, inspected, and immediately discarded when this
    function returns. Neither the image bytes nor any 12-digit Aadhaar number are
    written to S3, DynamoDB, or returned in full.
    """
    extracted: Dict[str, Any] = {}

    if image_base64:
        # Validate base64 in memory without writing to disk or S3
        raw_bytes = base64.b64decode(image_base64, validate=False)
        if bedrock_client is not None:
            try:
                extracted = bedrock_client.extract_aadhaar_derived_fields(raw_bytes)
            finally:
                # Explicitly drop reference to raw image bytes
                del raw_bytes
        else:
            del raw_bytes

    if not extracted and ocr_text_override:
        extracted = _parse_aadhaar_text_lines(ocr_text_override)

    # Ensure no full Aadhaar number leaks out even in preview
    safe_derived = {
        k: redact_aadhaar_numbers(str(v))
        for k, v in extracted.items()
        if k in ALLOWED_AADHAAR_DERIVED_FIELDS and v
    }

    return {
        "doc_type": "aadhaar_derived",
        "ephemeral_only": True,
        "image_stored": False,
        "full_number_stored": False,
        "derived_fields": safe_derived,
        "requires_user_confirmation": True,
    }


def _parse_aadhaar_text_lines(text: str) -> Dict[str, Any]:
    """Lightweight deterministic parser for Aadhaar OCR text (local/demo fallback)."""
    result: Dict[str, Any] = {}
    clean_text = redact_aadhaar_numbers(text)

    dob_match = re.search(
        r"(?:DOB|Date of Birth|जन्म तिथि)\s*[:\-]?\s*(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}-\d{2}-\d{2})",
        clean_text,
        re.IGNORECASE,
    )
    if dob_match:
        result["date_of_birth"] = dob_match.group(1)

    gender_match = re.search(r"\b(Male|Female|Transgender|Other)\b", clean_text, re.IGNORECASE)
    if gender_match:
        result["gender"] = gender_match.group(1).title()

    pin_match = re.search(r"\b([1-9]\d{5})\b", clean_text)
    if pin_match:
        result["pincode"] = pin_match.group(1)

    name_match = re.search(r"(?:Name|नाम)\s*[:\-]\s*([A-Za-z\s\.]{3,60})", clean_text)
    if name_match:
        result["full_name"] = name_match.group(1).strip()

    state_match = re.search(
        r"(Maharashtra|Karnataka|Uttar Pradesh|Bihar|Gujarat|Rajasthan|Tamil Nadu|Delhi|Madhya Pradesh)",
        clean_text,
        re.IGNORECASE,
    )
    if state_match:
        result["state"] = state_match.group(1).title()

    return result
