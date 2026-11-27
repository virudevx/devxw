"""Label-only portal form field mapper.

HARD RULES enforced here:
1. Send ONLY field LABELS (and safe structural metadata like tag/type), NEVER field values
   or student PII to the LLM.
2. Never map or fill sensitive credential/gatekeeper fields (passwords, OTPs, CAPTCHAs,
   submit buttons, full Aadhaar numbers).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# Fields that must NEVER be read, mapped, or filled by Yojana Saathi
BLOCKED_FIELD_PATTERNS = re.compile(
    r"(password|passwd|pwd|otp|captcha|security[\s_-]*code|pin|cvv|submit|aadhaar[\s_-]*no|aadhaar[\s_-]*number|uid[\s_-]*no)",
    re.IGNORECASE,
)

# Canonical vault keys that can be mapped onto scholarship portal fields
VAULT_KEY_SYNONYMS: Dict[str, List[str]] = {
    "full_name": ["applicant name", "student name", "full name", "candidate name", "name as per ssc", "name as per aadhaar"],
    "father_name": ["father name", "father's name", "guardian name", "parent name"],
    "mother_name": ["mother name", "mother's name"],
    "date_of_birth": ["date of birth", "dob", "birth date"],
    "gender": ["gender", "sex"],
    "email": ["email", "email id", "e-mail"],
    "mobile": ["mobile", "mobile number", "phone", "contact number"],
    "category": ["caste category", "category", "social category", "reservation category"],
    "annual_family_income_inr": ["annual income", "family income", "total income", "parent income"],
    "domicile_state": ["domicile state", "state", "permanent state"],
    "district": ["district", "home district"],
    "pincode": ["pincode", "pin code", "postal code", "zip"],
    "college_name": ["institute name", "college name", "institution name", "school/college"],
    "course_name": ["course name", "degree", "programme", "stream"],
    "academic_year": ["current year", "year of study", "academic year"],
    "previous_exam_percentage": ["previous percentage", "last exam percentage", "marks %", "ssc/hsc percentage"],
    "bank_account_number": ["bank account number", "account no", "account number"],
    "ifsc_code": ["ifsc", "ifsc code", "bank ifsc"],
    "bank_name": ["bank name"],
    "income_cert_number": ["income certificate number", "income cert no", "certificate number"],
    "caste_cert_number": ["caste certificate number", "caste cert no"],
}


def sanitize_fields_for_llm(raw_fields: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Strip all values and PII; retain ONLY field identifiers and labels."""
    sanitized: List[Dict[str, str]] = []
    for item in raw_fields:
        label = str(item.get("label", "")).strip()
        placeholder = str(item.get("placeholder", "")).strip()
        name_attr = str(item.get("name", "")).strip()
        field_id = str(item.get("field_id", "")).strip()
        input_type = str(item.get("input_type", "text")).strip().lower()

        combined = f"{label} {placeholder} {name_attr} {field_id}"
        if input_type in {"password", "hidden", "submit", "button", "file"}:
            continue
        if BLOCKED_FIELD_PATTERNS.search(combined):
            continue

        # Notice: `value` is intentionally NEVER copied here.
        sanitized.append(
            {
                "field_id": field_id or name_attr,
                "label": label,
                "placeholder": placeholder,
                "name": name_attr,
                "input_type": input_type,
            }
        )
    return sanitized


def map_labels_to_vault_keys(
    raw_fields: List[Dict[str, Any]],
    portal_adapter: Optional[Dict[str, Any]] = None,
    bedrock_client: Any = None,
) -> Dict[str, Any]:
    """Map portal form labels to canonical vault keys without exposing any student values."""
    label_only_fields = sanitize_fields_for_llm(raw_fields)
    adapter_rules = (portal_adapter or {}).get("field_map", {})

    mappings: List[Dict[str, Any]] = []
    unmatched_for_llm: List[Dict[str, str]] = []

    for f in label_only_fields:
        matched_key: Optional[str] = None
        confidence = 0.0
        source = "deterministic"

        # 1. Portal Adapter JSON exact selector/name/label match first
        for vault_key, adapter_spec in adapter_rules.items():
            if not isinstance(adapter_spec, dict):
                continue
            candidates = [c.lower() for c in adapter_spec.get("labels", [])]
            selectors = [s.lower() for s in adapter_spec.get("names", [])]
            if (
                f["name"].lower() in selectors
                or f["field_id"].lower() in selectors
                or f["label"].lower() in candidates
            ):
                matched_key = vault_key
                confidence = 0.99
                source = "portal_adapter"
                break

        # 2. Synonym fallback
        if matched_key is None:
            haystack = f"{f['label']} {f['placeholder']} {f['name']}".lower()
            for vault_key, synonyms in VAULT_KEY_SYNONYMS.items():
                if any(syn in haystack for syn in synonyms):
                    matched_key = vault_key
                    confidence = 0.85
                    source = "synonym_rule"
                    break

        if matched_key:
            mappings.append(
                {
                    "field_id": f["field_id"],
                    "label": f["label"],
                    "vault_key": matched_key,
                    "confidence": confidence,
                    "source": source,
                }
            )
        else:
            unmatched_for_llm.append(f)

    # 3. Optional Bedrock LLM mapping using ONLY labels (zero values!)
    if unmatched_for_llm and bedrock_client is not None:
        llm_mappings = bedrock_client.map_labels_only(
            fields=unmatched_for_llm,
            allowed_vault_keys=list(VAULT_KEY_SYNONYMS.keys()),
        )
        for m in llm_mappings:
            if m.get("vault_key") in VAULT_KEY_SYNONYMS:
                mappings.append(
                    {
                        "field_id": m["field_id"],
                        "label": m.get("label", ""),
                        "vault_key": m["vault_key"],
                        "confidence": m.get("confidence", 0.75),
                        "source": "bedrock_labels_only",
                    }
                )

    return {
        "sent_values_to_llm": False,
        "blocked_sensitive_fields_skipped": len(raw_fields) - len(label_only_fields),
        "mappings": mappings,
    }
