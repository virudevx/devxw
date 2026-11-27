"""Data-driven scholarship eligibility rule engine.

Adding new schemes requires adding JSON files in `backend/data/schemes/`, NOT code.
HARD RULE: Seed scheme records carry `verified: false` until human-verified against
official portal PDFs/GRs. The engine preserves and surfaces `verified` status clearly.
"""

from __future__ import annotations

from typing import Any, Dict, List


def evaluate_schemes(
    profile: Dict[str, Any],
    documents: List[Dict[str, Any]],
    schemes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate all scholarship schemes against student profile and confirmed documents."""
    doc_by_type = {
        d.get("doc_type"): d
        for d in documents
        if d.get("confirmed", True) and d.get("doc_type")
    }

    eligible_list: List[Dict[str, Any]] = []
    ineligible_list: List[Dict[str, Any]] = []

    for scheme in schemes:
        rules = scheme.get("eligibility_rules", {})
        reasons_pass: List[str] = []
        reasons_fail: List[str] = []

        # 1. Domicile state check
        allowed_states = [s.lower() for s in rules.get("domicile_states", [])]
        student_state = str(profile.get("domicile_state", "")).strip().lower()
        if allowed_states:
            if not student_state:
                reasons_fail.append("Domicile state is missing in your profile.")
            elif student_state in allowed_states or "all" in allowed_states:
                reasons_pass.append(f"Domicile state '{profile.get('domicile_state')}' matches scheme requirement.")
            else:
                reasons_fail.append(
                    f"Requires domicile in {', '.join(rules['domicile_states'])}; profile shows '{profile.get('domicile_state')}'."
                )

        # 2. Category check
        allowed_cats = [c.upper() for c in rules.get("categories", [])]
        student_cat = str(profile.get("category", "")).strip().upper()
        if allowed_cats:
            if not student_cat:
                reasons_fail.append("Social category is missing in your profile.")
            elif student_cat in allowed_cats or "ALL" in allowed_cats:
                reasons_pass.append(f"Category '{student_cat}' is covered by this scheme.")
            else:
                reasons_fail.append(
                    f"Applicable to {', '.join(rules['categories'])}; profile category is '{student_cat}'."
                )

        # 3. Family annual income cap check
        max_income = rules.get("max_family_income_inr")
        student_income = profile.get("annual_family_income_inr")
        if max_income is not None:
            if student_income is None:
                reasons_fail.append("Annual family income is not entered in your profile.")
            else:
                try:
                    inc_val = float(student_income)
                    if inc_val <= float(max_income):
                        reasons_pass.append(
                            f"Family income ₹{int(inc_val):,} is within the ₹{int(max_income):,} limit."
                        )
                    else:
                        reasons_fail.append(
                            f"Family income ₹{int(inc_val):,} exceeds the ₹{int(max_income):,} limit."
                        )
                except (TypeError, ValueError):
                    reasons_fail.append("Annual family income value is invalid.")

        # 4. Education level check
        allowed_levels = [lvl.lower() for lvl in rules.get("education_levels", [])]
        student_level = str(profile.get("education_level", "")).strip().lower()
        if allowed_levels:
            if not student_level:
                reasons_fail.append("Current education level is missing in your profile.")
            elif student_level in allowed_levels:
                reasons_pass.append(f"Education level '{profile.get('education_level')}' qualifies.")
            else:
                reasons_fail.append(
                    f"Requires {', '.join(rules['education_levels'])}; profile shows '{profile.get('education_level')}'."
                )

        # 5. Minimum previous exam percentage check
        min_pct = rules.get("min_previous_percentage")
        student_pct = profile.get("previous_exam_percentage")
        if min_pct is not None:
            if student_pct is None:
                reasons_fail.append("Previous exam percentage is missing in your profile.")
            else:
                try:
                    pct_val = float(student_pct)
                    if pct_val >= float(min_pct):
                        reasons_pass.append(f"Previous score {pct_val:.1f}% meets the ≥{min_pct}% threshold.")
                    else:
                        reasons_fail.append(f"Previous score {pct_val:.1f}% is below the required {min_pct}%.")
                except (TypeError, ValueError):
                    reasons_fail.append("Previous exam percentage is invalid.")

        # 6. Gender check (if scheme is gender-specific)
        allowed_genders = [g.lower() for g in rules.get("genders", [])]
        student_gender = str(profile.get("gender", "")).strip().lower()
        if allowed_genders:
            if not student_gender:
                reasons_fail.append("Gender is missing in your profile.")
            elif student_gender in allowed_genders:
                reasons_pass.append(f"Gender requirement ({', '.join(rules['genders'])}) met.")
            else:
                reasons_fail.append(f"Restricted to {', '.join(rules['genders'])}.")

        # Document checklist status
        checklist: List[Dict[str, Any]] = []
        for req_doc in scheme.get("required_documents", []):
            doc_type = req_doc.get("doc_type")
            doc_present = doc_type in doc_by_type
            checklist.append(
                {
                    "doc_type": doc_type,
                    "label": req_doc.get("label", doc_type),
                    "mandatory": req_doc.get("mandatory", True),
                    "status": "ready" if doc_present else "missing",
                }
            )

        ready_docs = sum(1 for c in checklist if c["status"] == "ready")
        result_entry = {
            "scheme_id": scheme.get("scheme_id"),
            "name": scheme.get("name"),
            "portal_id": scheme.get("portal_id"),
            "portal_name": scheme.get("portal_name"),
            "benefit_summary": scheme.get("benefit_summary"),
            "deadline": scheme.get("deadline"),
            "official_source_url": scheme.get("official_source_url"),
            "verified": bool(scheme.get("verified", False)),
            "verification_note": scheme.get(
                "verification_note",
                "Draft seed record — verify against official portal GR before applying.",
            ),
            "eligible": len(reasons_fail) == 0,
            "reasons_pass": reasons_pass,
            "reasons_fail": reasons_fail,
            "document_checklist": checklist,
            "documents_ready_count": ready_docs,
            "documents_total_count": len(checklist),
        }

        if result_entry["eligible"]:
            eligible_list.append(result_entry)
        else:
            ineligible_list.append(result_entry)

    return {
        "eligible_count": len(eligible_list),
        "ineligible_count": len(ineligible_list),
        "eligible_schemes": eligible_list,
        "other_schemes": ineligible_list,
    }
