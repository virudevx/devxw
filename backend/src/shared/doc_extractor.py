"""Strict-JSON Document Extractor (Bedrock Claude Vision + Textract English fallback).

Enforces:
- Strict JSON output schema per docType (9 supported scholarship document types)
- Returns null for any unreadable field and NEVER guesses
- Capped output tokens (MAX_OUTPUT_TOKENS = 512)
- Textract used ONLY as fallback for English printed forms
- AADHAAR RULE: keeps ONLY name, date_of_birth, last4_digits; redacts any 12-digit number
"""

from __future__ import annotations

import base64
import json
import os
import re
from typing import Any, Dict, List, Optional

MAX_OUTPUT_TOKENS = 512
AADHAAR_FULL_REGEX = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")

SUPPORTED_DOC_TYPES = (
    "aadhaar_masked",
    "pan",
    "marksheet_10",
    "marksheet_12",
    "income_cert",
    "caste_cert",
    "domicile",
    "bank_passbook",
    "admission_fee_receipt",
)

DOC_TYPE_SCHEMAS: Dict[str, List[str]] = {
    "aadhaar_masked": ["name", "date_of_birth", "last4_digits", "language"],
    "pan": ["name", "father_name", "date_of_birth", "pan_last4", "language"],
    "marksheet_10": ["name", "father_name", "mother_name", "date_of_birth", "issuer", "issue_date", "percentage", "language"],
    "marksheet_12": ["name", "father_name", "mother_name", "date_of_birth", "issuer", "issue_date", "percentage", "language"],
    "income_cert": ["name", "father_name", "issuer", "issue_date", "amount", "validity", "certificate_number", "language"],
    "caste_cert": ["name", "father_name", "category", "issuer", "issue_date", "validity", "certificate_number", "language"],
    "domicile": ["name", "father_name", "state", "district", "issuer", "issue_date", "validity", "certificate_number", "language"],
    "bank_passbook": ["account_holder_name", "bank_name", "ifsc_code", "account_last4", "aadhaar_seeded", "language"],
    "admission_fee_receipt": ["name", "institution", "course", "amount", "issue_date", "academic_year", "language"],
}


def build_extraction_prompt(doc_type: str) -> str:
    """Build a strict-JSON prompt tailored to the document type."""
    if doc_type not in DOC_TYPE_SCHEMAS:
        raise ValueError(f"Unsupported docType: {doc_type}")
    keys = DOC_TYPE_SCHEMAS[doc_type]
    aadhaar_note = (
        "CRITICAL AADHAAR RULE: Never output a 12-digit Aadhaar number. Extract ONLY name, "
        "date_of_birth (YYYY-MM-DD), last4_digits (4 digits), and language. "
        if doc_type == "aadhaar_masked"
        else ""
    )
    return (
        f"Extract fields from this Indian student document of type '{doc_type}'. "
        f"{aadhaar_note}"
        f"Return ONLY a valid JSON object with exact keys: {json.dumps(keys)}. "
        "Use ISO YYYY-MM-DD for dates when readable. "
        "Return null for any field that is missing or unreadable, and NEVER guess."
    )


def normalize_extracted_payload(doc_type: str, raw_fields: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure every schema key exists (defaulting to None) and enforce Aadhaar sanitization."""
    schema_keys = DOC_TYPE_SCHEMAS[doc_type]
    normalized: Dict[str, Any] = {}
    for key in schema_keys:
        val = raw_fields.get(key)
        if isinstance(val, str):
            val = val.strip()
            if not val or val.lower() in {"null", "none", "n/a", "unknown"}:
                val = None
            elif AADHAAR_FULL_REGEX.search(val):
                # Never allow a 12-digit Aadhaar number in any extracted field
                if key == "last4_digits":
                    digits = re.sub(r"\D", "", val)
                    val = digits[-4:] if len(digits) >= 4 else None
                else:
                    val = AADHAAR_FULL_REGEX.sub("[REDACTED-AADHAAR]", val)
        normalized[key] = val

    if doc_type == "aadhaar_masked" and normalized.get("last4_digits"):
        digits = re.sub(r"\D", "", str(normalized["last4_digits"]))
        normalized["last4_digits"] = digits[-4:] if len(digits) >= 4 else None

    return normalized


class DocumentExtractor:
    """Extracts structured JSON from uploaded documents using Bedrock Vision + Textract fallback."""

    def __init__(self, bedrock_client: Any = None, textract_client: Any = None) -> None:
        self.model_id = os.environ.get(
            "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"
        )
        self._bedrock = bedrock_client
        self._textract = textract_client
        if self._bedrock is None and os.environ.get("USE_LOCAL_STORE") != "1" and os.environ.get("AWS_REGION"):
            try:
                import boto3  # type: ignore

                self._bedrock = boto3.client("bedrock-runtime")
                self._textract = boto3.client("textract")
            except Exception:
                pass

    def extract(
        self,
        doc_type: str,
        file_bytes: Optional[bytes] = None,
        mime_type: str = "image/jpeg",
        synthetic_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run Bedrock Vision (primary), Textract (English printed fallback), or local synthetic parser."""
        if doc_type not in DOC_TYPE_SCHEMAS:
            raise ValueError(f"Unsupported docType: {doc_type}")

        prompt = build_extraction_prompt(doc_type)
        raw_extracted: Dict[str, Any] = {}
        provider = "synthetic_local"

        if self._bedrock is not None and file_bytes and mime_type.startswith("image/"):
            try:
                body = json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": MAX_OUTPUT_TOKENS,
                        "temperature": 0,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "image",
                                        "source": {
                                            "type": "base64",
                                            "media_type": mime_type,
                                            "data": base64.b64encode(file_bytes).decode("ascii"),
                                        },
                                    },
                                    {"type": "text", "text": prompt},
                                ],
                            }
                        ],
                    }
                )
                resp = self._bedrock.invoke_model(modelId=self.model_id, body=body)
                payload = json.loads(resp["body"].read())
                text_out = payload["content"][0]["text"]
                match = re.search(r"\{.*\}", text_out, re.DOTALL)
                if match:
                    raw_extracted = json.loads(match.group(0))
                    provider = "bedrock_claude_vision"
            except Exception:
                raw_extracted = {}

        # Textract fallback ONLY for English printed forms when Bedrock did not yield fields
        if not raw_extracted and self._textract is not None and file_bytes:
            try:
                tr_resp = self._textract.detect_document_text(Document={"Bytes": file_bytes})
                lines = [
                    b["Text"]
                    for b in tr_resp.get("Blocks", [])
                    if b.get("BlockType") == "LINE"
                ]
                synthetic_text = "\n".join(lines)
                provider = "textract_english_fallback"
            except Exception:
                pass

        if not raw_extracted and synthetic_text:
            raw_extracted = _parse_synthetic_text(doc_type, synthetic_text)

        return {
            "provider": provider,
            "fields": normalize_extracted_payload(doc_type, raw_extracted),
        }


def _parse_synthetic_text(doc_type: str, text: str) -> Dict[str, Any]:
    """Deterministic parser for English/Hindi/Marathi synthetic test fixtures (no guessing)."""
    out: Dict[str, Any] = {}
    # Extract last 4 digits if Aadhaar masked pattern XXXX-XXXX-1234 or full 12 digits appear
    if doc_type == "aadhaar_masked":
        m_last4 = re.search(r"(?:XXXX[\s-]*XXXX[\s-]*|last4\s*[:\-]\s*)(\d{4})", text, re.IGNORECASE)
        if m_last4:
            out["last4_digits"] = m_last4.group(1)
        else:
            m_full = AADHAAR_FULL_REGEX.search(text)
            if m_full:
                out["last4_digits"] = re.sub(r"\D", "", m_full.group(0))[-4:]

    # Scrub any full Aadhaar numbers before running remaining regexes
    safe_text = AADHAAR_FULL_REGEX.sub("[REDACTED-AADHAAR]", text)

    patterns = {
        "name": r"(?:Applicant Name|Student Name|Account Holder|Name|नाम|नाव)\s*[:\-]\s*([^\n]+)",
        "account_holder_name": r"(?:Account Holder|Holder Name|Name)\s*[:\-]\s*([^\n]+)",
        "father_name": r"(?:Father(?:'s)? Name|पिता का नाम|वडिलांचे नाव)\s*[:\-]\s*([^\n]+)",
        "mother_name": r"(?:Mother(?:'s)? Name|माता का नाम|आईचे नाव)\s*[:\-]\s*([^\n]+)",
        "date_of_birth": r"(?:Date of Birth|DOB|जन्म तिथि|जन्मतारीख)\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})",
        "issuer": r"(?:Issuer|Issuing Authority|Board|University)\s*[:\-]\s*([^\n]+)",
        "issue_date": r"(?:Issue Date|Issued On|Date of Issue)\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})",
        "validity": r"(?:Valid Until|Validity|Valid Upto)\s*[:\-]\s*([^\n]+)",
        "certificate_number": r"(?:Certificate No|Cert No)\s*[:\-]\s*([A-Z0-9\-\/]+)",
        "category": r"(?:Category|Caste Category|Caste)\s*[:\-]\s*([^\n]+)",
        "state": r"(?:State)\s*[:\-]\s*([^\n]+)",
        "district": r"(?:District)\s*[:\-]\s*([^\n]+)",
        "bank_name": r"(?:Bank Name|Bank)\s*[:\-]\s*([^\n]+)",
        "ifsc_code": r"(?:IFSC(?:\s*Code)?)\s*[:\-]\s*([A-Z]{4}0[A-Z0-9]{6})",
        "institution": r"(?:Institution|College)\s*[:\-]\s*([^\n]+)",
        "course": r"(?:Course|Programme)\s*[:\-]\s*([^\n]+)",
        "academic_year": r"(?:Academic Year)\s*[:\-]\s*([^\n]+)",
        "language": r"(?:Language)\s*[:\-]\s*([a-zA-Z]+)",
    }

    for key, pat in patterns.items():
        m = re.search(pat, safe_text, re.IGNORECASE)
        if m:
            out[key] = m.group(1).strip()

    m_amt = re.search(r"(?:Annual Income|Income|Amount)\s*[:\-]\s*(?:Rs\.?|INR|₹)?\s*([\d,]+)", safe_text, re.IGNORECASE)
    if m_amt:
        out["amount"] = int(m_amt.group(1).replace(",", ""))

    m_pct = re.search(r"(?:Percentage|Marks)\s*[:\-]\s*(\d{2,3}(?:\.\d{1,2})?)\s*%?", safe_text, re.IGNORECASE)
    if m_pct:
        out["percentage"] = float(m_pct.group(1))

    m_acct4 = re.search(r"(?:Account Last4|A/C Last4|Account No)\s*[:\-]\s*[Xx\*]*(\d{4})\b", safe_text, re.IGNORECASE)
    if m_acct4:
        out["account_last4"] = m_acct4.group(1)

    m_seeded = re.search(r"(?:Aadhaar Seeded|NPCI Seeded)\s*[:\-]\s*(true|false|yes|no)", safe_text, re.IGNORECASE)
    if m_seeded:
        out["aadhaar_seeded"] = m_seeded.group(1).lower() in {"true", "yes"}

    return out
