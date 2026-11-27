"""AWS service integrations (Bedrock Claude, Textract fallback, S3, SES) with local demo fallbacks."""

from __future__ import annotations

import base64
import json
import os
import re
from typing import Any, Dict, List, Optional


class BedrockHelper:
    """Wrapper for Amazon Bedrock Claude (vision + text) with strict safety prompts."""

    def __init__(self) -> None:
        self.model_id = os.environ.get(
            "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"
        )
        self._client = None
        if os.environ.get("USE_LOCAL_STORE") != "1" and os.environ.get("AWS_REGION"):
            try:
                import boto3  # type: ignore

                self._client = boto3.client("bedrock-runtime")
            except Exception:
                self._client = None

    def extract_document_fields(
        self,
        doc_type: str,
        file_bytes: Optional[bytes] = None,
        mime_type: str = "image/jpeg",
        ocr_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Extract structured fields from a non-Aadhaar certificate via Bedrock or Textract fallback."""
        if self._client is not None and file_bytes:
            prompt = (
                f"Extract structured scholarship document fields for document type '{doc_type}'. "
                "Return ONLY valid JSON with keys relevant to the document such as: "
                "full_name, father_name, date_of_birth (YYYY-MM-DD), annual_family_income_inr, "
                "certificate_number, issue_date (YYYY-MM-DD), valid_until (YYYY-MM-DD), "
                "issuing_authority, caste_category, domicile_state, account_holder_name, "
                "bank_account_number, ifsc_code, bank_name, percentage."
            )
            content: List[Dict[str, Any]] = []
            if mime_type.startswith("image/"):
                content.append(
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": mime_type,
                            "data": base64.b64encode(file_bytes).decode("ascii"),
                        },
                    }
                )
            content.append({"type": "text", "text": prompt})
            try:
                body = json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": 800,
                        "temperature": 0,
                        "messages": [{"role": "user", "content": content}],
                    }
                )
                resp = self._client.invoke_model(modelId=self.model_id, body=body)
                payload = json.loads(resp["body"].read())
                text_out = payload["content"][0]["text"]
                match = re.search(r"\{.*\}", text_out, re.DOTALL)
                if match:
                    return json.loads(match.group(0))
            except Exception:
                # Fall through to Textract / deterministic OCR fallback
                pass

        # Textract fallback when running on AWS without Bedrock image success
        if not ocr_text and file_bytes and os.environ.get("USE_LOCAL_STORE") != "1":
            try:
                import boto3  # type: ignore

                textract = boto3.client("textract")
                tr_resp = textract.detect_document_text(Document={"Bytes": file_bytes})
                lines = [
                    b["Text"]
                    for b in tr_resp.get("Blocks", [])
                    if b.get("BlockType") == "LINE"
                ]
                ocr_text = "\n".join(lines)
            except Exception:
                ocr_text = None

        return _deterministic_doc_parse(doc_type, ocr_text or "")

    def extract_aadhaar_derived_fields(self, raw_bytes: bytes) -> Dict[str, Any]:
        """Extract ONLY derived demographic fields from Aadhaar image bytes in memory."""
        if self._client is None:
            return {}
        prompt = (
            "Read this Indian Aadhaar card image IN MEMORY. "
            "Do NOT return the 12-digit Aadhaar number under any circumstances. "
            "Return ONLY a JSON object with keys: full_name, date_of_birth (YYYY-MM-DD), "
            "gender, care_of, state, district, pincode."
        )
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 400,
                "temperature": 0,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": base64.b64encode(raw_bytes).decode("ascii"),
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
            }
        )
        try:
            resp = self._client.invoke_model(modelId=self.model_id, body=body)
            payload = json.loads(resp["body"].read())
            text_out = payload["content"][0]["text"]
            match = re.search(r"\{.*\}", text_out, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except Exception:
            return {}
        return {}

    def map_labels_only(
        self, fields: List[Dict[str, str]], allowed_vault_keys: List[str]
    ) -> List[Dict[str, Any]]:
        """Ask Bedrock to map ONLY field labels (zero student values) to canonical vault keys."""
        if self._client is None or not fields:
            return []
        system = (
            "You map HTML form field LABELS (no values are provided) to canonical scholarship "
            "vault keys. Return ONLY a JSON array of objects: "
            '[{"field_id": "...", "vault_key": "...", "confidence": 0.8}]. '
            "Never invent keys outside the allowed list."
        )
        user_msg = json.dumps(
            {"allowed_vault_keys": allowed_vault_keys, "form_fields": fields}
        )
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "temperature": 0,
                "system": system,
                "messages": [{"role": "user", "content": user_msg}],
            }
        )
        try:
            resp = self._client.invoke_model(modelId=self.model_id, body=body)
            payload = json.loads(resp["body"].read())
            text_out = payload["content"][0]["text"]
            match = re.search(r"\[.*\]", text_out, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except Exception:
            return []
        return []

    def synthesize_curated_answer(
        self,
        query: str,
        curated_entries: List[Dict[str, Any]],
        language: str = "en",
    ) -> Optional[str]:
        """Summarize ONLY from curated official sources; never invent facts."""
        if self._client is None or not curated_entries:
            return None
        lang_label = {"en": "English", "hi": "Hindi", "mr": "Marathi"}.get(
            language, "English"
        )
        system = (
            f"You are Yojana Saathi's scholarship assistant. Respond in {lang_label}. "
            "STRICT RULE: Answer ONLY using the provided verified official sources. "
            "Do NOT add any rules, URLs, or steps not present in the context."
        )
        user_msg = json.dumps({"student_problem": query, "curated_sources": curated_entries})
        body = json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "temperature": 0,
                "system": system,
                "messages": [{"role": "user", "content": user_msg}],
            }
        )
        try:
            resp = self._client.invoke_model(modelId=self.model_id, body=body)
            payload = json.loads(resp["body"].read())
            return payload["content"][0]["text"].strip()
        except Exception:
            return None


def _deterministic_doc_parse(doc_type: str, text: str) -> Dict[str, Any]:
    """Deterministic key-value extraction fallback for local demo and Textract lines."""
    fields: Dict[str, Any] = {}
    if not text:
        return fields

    patterns = {
        "full_name": r"(?:Applicant Name|Student Name|Name|Holder Name)\s*[:\-]\s*([A-Za-z\s\.]{3,60})",
        "father_name": r"(?:Father(?:'s)? Name|Guardian|S/O|D/O)\s*[:\-]\s*([A-Za-z\s\.]{3,60})",
        "date_of_birth": r"(?:DOB|Date of Birth)\s*[:\-]\s*(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}-\d{2}-\d{2})",
        "certificate_number": r"(?:Certificate No|Cert\.? No|Barcode No)\s*[:\-]\s*([A-Z0-9\-\/]{5,30})",
        "issue_date": r"(?:Issue Date|Issued On|Date of Issue)\s*[:\-]\s*(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}-\d{2}-\d{2})",
        "valid_until": r"(?:Valid Upto|Valid Until|Expiry Date)\s*[:\-]\s*(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}-\d{2}-\d{2})",
        "ifsc_code": r"(?:IFSC(?:\s*Code)?)\s*[:\-]?\s*([A-Z]{4}0[A-Z0-9]{6})",
        "bank_account_number": r"(?:Account No|A/C No|Account Number)\s*[:\-]?\s*(\d{9,18})",
    }
    for key, pat in patterns.items():
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            fields[key] = m.group(1).strip()

    if doc_type == "income_certificate":
        inc = re.search(r"(?:Annual Income|Total Income)\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+)", text, re.IGNORECASE)
        if inc:
            fields["annual_family_income_inr"] = int(inc.group(1).replace(",", ""))
    elif doc_type == "bank_passbook" and fields.get("full_name"):
        fields["account_holder_name"] = fields.pop("full_name")
    elif doc_type == "marksheet":
        pct = re.search(r"(?:Percentage|Marks)\s*[:\-]?\s*(\d{2,3}(?:\.\d{1,2})?)\s*%?", text, re.IGNORECASE)
        if pct:
            fields["percentage"] = float(pct.group(1))

    return fields
