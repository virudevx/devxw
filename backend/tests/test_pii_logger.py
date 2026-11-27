"""Unit tests for PII-safe structured logging utility."""

from __future__ import annotations

import json
import logging

from shared.pii_logger import PiiSafeLogger, pseudonymize_user_id, redact_text, sanitize_value


def test_redact_text_masks_indian_pii():
    raw = (
        "Student Aadhaar 1234 5678 9012 phone +91 9876543210 "
        "email student@example.in account 12345678901234 Bearer aaa.bbb.ccc"
    )
    redacted = redact_text(raw)
    assert "1234 5678 9012" not in redacted
    assert "9876543210" not in redacted
    assert "student@example.in" not in redacted
    assert "12345678901234" not in redacted
    assert "aaa.bbb.ccc" not in redacted
    assert "[REDACTED-AADHAAR]" in redacted
    assert "[REDACTED-PHONE]" in redacted
    assert "[REDACTED-EMAIL]" in redacted
    assert "[REDACTED-JWT]" in redacted


def test_sanitize_value_redacts_sensitive_keys_recursively():
    payload = {
        "full_name": "Aarav Patil",
        "email": "aarav@college.edu",
        "aadhaar_number": "123456789012",
        "nested": {
            "bank_account_number": "998877665544",
            "scheme_id": "mahadbt_post_matric_sc",
        },
        "step": "profile_saved",
    }
    clean = sanitize_value(payload)
    assert clean["full_name"] == "[REDACTED]"
    assert clean["email"] == "[REDACTED]"
    assert clean["aadhaar_number"] == "[REDACTED]"
    assert clean["nested"]["bank_account_number"] == "[REDACTED]"
    assert clean["nested"]["scheme_id"] == "mahadbt_post_matric_sc"
    assert clean["step"] == "profile_saved"


def test_pii_safe_logger_emits_pseudonymized_json(caplog):
    logger = PiiSafeLogger("test-pii-logger")
    # Attach pytest caplog handler temporarily
    logger._logger.addHandler(caplog.handler)
    with caplog.at_level(logging.INFO):
        record = logger.info(
            "profile_updated",
            user_id="cognito-sub-12345",
            request_id="req-99",
            full_name="Priya Deshmukh",
            note="Contact 9876543210",
        )

    assert record["user_ref"] == pseudonymize_user_id("cognito-sub-12345")
    assert "cognito-sub-12345" not in json.dumps(record)
    assert "Priya Deshmukh" not in json.dumps(record)
    assert "9876543210" not in json.dumps(record)
    assert record["details"]["full_name"] == "[REDACTED]"
    assert "[REDACTED-PHONE]" in record["details"]["note"]
