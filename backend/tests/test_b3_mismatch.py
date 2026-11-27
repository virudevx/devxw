"""Step B3 Unit Tests: Deterministic Mismatch Engine.

Validates:
- 30+ tests covering Indian-name edge cases, honorifics, initials, Devanagari transliteration,
  variant tables, false-positive protection (different people with similar names).
- DOB multi-format normalisation and real conflict detection.
- Cross-document consistency: applicant name, parents, DOB, gender, bank holder,
  Aadhaar seeding, income validity, caste vs declared category, domicile.
- Full contract compliance: severity BLOCKER | WARNING | OK, readyToApply, blockerCount, warningCount.
- Purely deterministic in code; never calls Bedrock or any LLM.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Dict, List

import pytest
from handlers.mismatch import handle_request
from shared.doc_repo import DocumentRepository
from shared.mismatch import (
    NameMatchResult,
    check_mismatches,
    compare_names,
    normalize_dob,
    normalize_gender,
    normalize_name,
    parse_date_flexible,
    transliterate_devanagari,
)
from shared.phase1_repo import IdentityRepository, InMemoryAwsBackend


# =============================================================================
# 1. Name Normalisation, Honorifics & Transliteration Tests
# =============================================================================

def test_exact_name_match():
    status, _, score = compare_names("Rajesh Kumar", "Rajesh Kumar")
    assert status == NameMatchResult.EXACT
    assert score == 1.0


def test_case_and_whitespace_insensitivity():
    status, _, _ = compare_names("  rajesh   kumar  ", "RAJESH KUMAR")
    assert status == NameMatchResult.EXACT


def test_punctuation_stripping():
    status, _, _ = compare_names("Rajesh, Kumar.", "Rajesh Kumar")
    assert status == NameMatchResult.EXACT


def test_honorific_stripping_shri_shree():
    status, _, _ = compare_names("Shri Rajesh Kumar", "Rajesh Kumar")
    assert status == NameMatchResult.EXACT

    status2, _, _ = compare_names("Shree Rajesh Kumar", "Rajesh Kumar")
    assert status2 == NameMatchResult.EXACT


def test_honorific_stripping_smt_kumari():
    status, _, _ = compare_names("Smt. Sunita Devi", "Sunita Devi")
    assert status == NameMatchResult.EXACT

    status2, _, _ = compare_names("Kumari Pooja Sharma", "Pooja Sharma")
    assert status2 == NameMatchResult.EXACT


def test_honorific_stripping_mr_mrs_dr_late():
    assert normalize_name("Dr. Aarav Patil") == "aarav patil"
    assert normalize_name("Mr. Aarav Patil") == "aarav patil"
    assert normalize_name("Mrs. Anjali Patil") == "anjali patil"
    assert normalize_name("Late Suresh Patil") == "suresh patil"


def test_devanagari_transliteration_exact():
    # 'राजेश कुमार' -> 'rajesh kumar'
    norm = normalize_name("राजेश कुमार")
    assert "rajesh" in norm and "kumar" in norm

    status, _, _ = compare_names("राजेश कुमार", "Rajesh Kumar")
    assert status in (NameMatchResult.EXACT, NameMatchResult.VARIANT)


def test_devanagari_transliteration_marathi():
    norm = normalize_name("सुनीता पाटील")
    assert "sunita" in norm and "patil" in norm


# =============================================================================
# 2. Variant Table & Initials Tests
# =============================================================================

def test_name_variant_mohd_vs_mohammad():
    # Prompt explicit requirement: 'Mohd' vs 'Mohammad' counts as OK
    status, _, score = compare_names("Mohd Farhan", "Mohammad Farhan")
    assert status == NameMatchResult.VARIANT
    assert score >= 0.95


def test_name_variant_md_vs_muhammad():
    status, _, score = compare_names("Md. Imran", "Muhammad Imran")
    assert status == NameMatchResult.VARIANT
    assert score >= 0.95


def test_name_variant_laxmi_vs_lakshmi():
    status, _, score = compare_names("Laxmi Narayan", "Lakshmi Narayan")
    assert status == NameMatchResult.VARIANT


def test_name_variant_chaudhary_vs_choudhary():
    status, _, score = compare_names("Amit Chaudhary", "Amit Choudhary")
    assert status == NameMatchResult.VARIANT


def test_name_variant_yadav_vs_jadhav():
    status, _, score = compare_names("Suresh Yadav", "Suresh Jadhav")
    assert status == NameMatchResult.VARIANT


def test_name_variant_prasad_vs_parsad():
    status, _, score = compare_names("Ramesh Prasad", "Ramesh Parsad")
    assert status == NameMatchResult.VARIANT


def test_token_order_reordering():
    # E.g. Surname first vs First name first
    status, _, _ = compare_names("Patil Rajesh Suresh", "Rajesh Suresh Patil")
    assert status == NameMatchResult.TOKEN_REORDER


def test_initial_expansion_r_kumar_vs_rajesh_kumar():
    # Prompt explicit requirement: 'R. Kumar' vs 'Rajesh Kumar' is flagged with sensible severity
    status, _, _ = compare_names("R. Kumar", "Rajesh Kumar")
    assert status == NameMatchResult.INITIAL_MATCH


def test_initial_expansion_middle_name():
    status, _, _ = compare_names("Aarav S. Patil", "Aarav Suresh Patil")
    assert status == NameMatchResult.INITIAL_MATCH


def test_initial_conflict_r_vs_s_kumar():
    status, _, _ = compare_names("R. Kumar", "Suresh Kumar")
    assert status == NameMatchResult.INITIAL_CONFLICT


def test_middle_name_omission():
    status, _, _ = compare_names("Rajesh Patil", "Rajesh Suresh Patil")
    assert status == NameMatchResult.INITIAL_MATCH


# =============================================================================
# 3. False-Positive Protection Tests (Different People MUST NOT Match)
# =============================================================================

def test_false_positive_rajesh_vs_rakesh():
    # Only 1 letter differs (j vs k), but these are different individuals!
    status, _, _ = compare_names("Rajesh Kumar", "Rakesh Kumar")
    assert status == NameMatchResult.MISMATCH


def test_false_positive_pooja_sharma_vs_pooja_verma():
    # Same first name, different surname
    status, _, _ = compare_names("Pooja Sharma", "Pooja Verma")
    assert status == NameMatchResult.MISMATCH


def test_false_positive_amit_vs_ajit_singh():
    status, _, _ = compare_names("Amit Singh", "Ajit Singh")
    assert status == NameMatchResult.MISMATCH


def test_false_positive_sunita_vs_anita_devi():
    status, _, _ = compare_names("Sunita Devi", "Anita Devi")
    assert status == NameMatchResult.MISMATCH


def test_false_positive_ramesh_vs_suresh():
    status, _, _ = compare_names("Ramesh Patil", "Suresh Patil")
    assert status == NameMatchResult.MISMATCH


# =============================================================================
# 4. Date of Birth Normalisation & Comparison Tests
# =============================================================================

def test_dob_flexible_parsing_dd_mm_yyyy():
    assert parse_date_flexible("12/01/2003") == date(2003, 1, 12)
    assert parse_date_flexible("12-01-2003") == date(2003, 1, 12)
    assert parse_date_flexible("12.01.2003") == date(2003, 1, 12)


def test_dob_flexible_parsing_yyyy_mm_dd():
    assert parse_date_flexible("2003-01-12") == date(2003, 1, 12)
    assert parse_date_flexible("2003/01/12") == date(2003, 1, 12)


def test_dob_flexible_parsing_textual_month():
    assert parse_date_flexible("12 Jan 2003") == date(2003, 1, 12)
    assert parse_date_flexible("12 January 2003") == date(2003, 1, 12)
    assert parse_date_flexible("12-Jan-2003") == date(2003, 1, 12)
    assert parse_date_flexible("Jan 12, 2003") == date(2003, 1, 12)


def test_dob_flexible_parsing_ordinals():
    assert parse_date_flexible("12th Jan 2003") == date(2003, 1, 12)
    assert parse_date_flexible("1st August 2004") == date(2004, 8, 1)


def test_dob_flexible_parsing_two_digit_year():
    assert parse_date_flexible("12/01/03") == date(2003, 1, 12)


def test_dob_format_variants_count_as_ok():
    # Prompt explicit requirement: DOB format variants count as OK
    profile = {"full_name": "Rajesh Kumar", "date_of_birth": "12/01/2003"}
    docs = [
        {
            "docType": "marksheet_10",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "date_of_birth": "2003-01-12"},
        },
        {
            "docType": "aadhaar_derived",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "date_of_birth": "12 Jan 2003"},
        },
    ]
    res = check_mismatches(profile, docs)
    dob_findings = [f for f in res["findings"] if f["field"] == "date_of_birth"]
    assert len(dob_findings) >= 1
    assert all(f["severity"] == "OK" for f in dob_findings)
    assert res["readyToApply"] is True


def test_dob_real_conflict_is_blocker():
    # Prompt explicit requirement: a real DOB conflict is a BLOCKER
    profile = {"full_name": "Rajesh Kumar", "date_of_birth": "12/01/2003"}
    docs = [
        {
            "docType": "marksheet_10",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "date_of_birth": "15/01/2003"},
        }
    ]
    res = check_mismatches(profile, docs)
    dob_findings = [f for f in res["findings"] if f["field"] == "date_of_birth"]
    assert len(dob_findings) == 1
    assert dob_findings[0]["severity"] == "BLOCKER"
    assert res["readyToApply"] is False
    assert res["blockerCount"] >= 1


# =============================================================================
# 5. Cross-Document Full Consistency Engine Tests
# =============================================================================

def test_applicant_name_initial_is_warning():
    # Prompt: 'R. Kumar' vs 'Rajesh Kumar' is flagged with a sensible severity (WARNING)
    profile = {"full_name": "Rajesh Kumar"}
    docs = [
        {
            "docType": "marksheet_12",
            "confirmed": True,
            "fields": {"full_name": "R. Kumar"},
        }
    ]
    res = check_mismatches(profile, docs)
    name_findings = [f for f in res["findings"] if f["field"] == "full_name"]
    assert len(name_findings) == 1
    assert name_findings[0]["severity"] == "WARNING"
    assert res["warningCount"] == 1
    assert res["blockerCount"] == 0
    assert res["readyToApply"] is True  # Warnings do not block submission


def test_applicant_name_mismatch_is_blocker():
    profile = {"full_name": "Rajesh Kumar"}
    docs = [
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {"full_name": "Suresh Kumar"},
        }
    ]
    res = check_mismatches(profile, docs)
    name_findings = [f for f in res["findings"] if f["field"] == "full_name"]
    assert len(name_findings) == 1
    assert name_findings[0]["severity"] == "BLOCKER"
    assert res["blockerCount"] == 1
    assert res["readyToApply"] is False


def test_gender_match_and_mismatch():
    assert normalize_gender("M") == "MALE"
    assert normalize_gender("Female") == "FEMALE"

    # Match
    profile_ok = {"full_name": "Pooja Sharma", "gender": "Female"}
    docs_ok = [
        {"docType": "aadhaar_derived", "confirmed": True, "fields": {"full_name": "Pooja Sharma", "gender": "F"}}
    ]
    res_ok = check_mismatches(profile_ok, docs_ok)
    g_ok = [f for f in res_ok["findings"] if f["field"] == "gender"]
    assert len(g_ok) == 1 and g_ok[0]["severity"] == "OK"

    # Mismatch
    profile_bad = {"full_name": "Pooja Sharma", "gender": "Female"}
    docs_bad = [
        {"docType": "aadhaar_derived", "confirmed": True, "fields": {"full_name": "Pooja Sharma", "gender": "Male"}}
    ]
    res_bad = check_mismatches(profile_bad, docs_bad)
    g_bad = [f for f in res_bad["findings"] if f["field"] == "gender"]
    assert len(g_bad) == 1 and g_bad[0]["severity"] == "BLOCKER"


def test_father_name_prefix_strip_and_match():
    profile = {"full_name": "Rajesh Kumar", "father_name": "Ramesh Kumar"}
    docs = [
        {
            "docType": "marksheet_10",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "father_name": "S/O Ramesh Kumar"},
        }
    ]
    res = check_mismatches(profile, docs)
    f_findings = [f for f in res["findings"] if f["field"] == "father_name"]
    assert len(f_findings) == 1
    assert f_findings[0]["severity"] == "OK"


def test_father_name_mismatch_is_blocker():
    profile = {"full_name": "Rajesh Kumar", "father_name": "Ramesh Kumar"}
    docs = [
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "father_name": "Mahesh Kumar"},
        }
    ]
    res = check_mismatches(profile, docs)
    f_findings = [f for f in res["findings"] if f["field"] == "father_name"]
    assert len(f_findings) == 1
    assert f_findings[0]["severity"] == "BLOCKER"


def test_bank_holder_match():
    profile = {"full_name": "Rajesh Kumar"}
    docs = [
        {
            "docType": "bank_passbook",
            "confirmed": True,
            "fields": {"account_holder_name": "Rajesh Kumar", "aadhaar_seeded": True},
        }
    ]
    res = check_mismatches(profile, docs)
    bank_findings = [f for f in res["findings"] if f["field"] == "bank_account_holder"]
    assert len(bank_findings) == 1
    assert bank_findings[0]["severity"] == "OK"


def test_bank_holder_mismatch_third_party():
    # Crucial requirement: Account must be in student's name
    profile = {"full_name": "Rajesh Kumar"}
    docs = [
        {
            "docType": "bank_passbook",
            "confirmed": True,
            "fields": {"account_holder_name": "Ramesh Kumar (Father)", "aadhaar_seeded": True},
        }
    ]
    res = check_mismatches(profile, docs)
    bank_findings = [f for f in res["findings"] if f["field"] == "bank_account_holder"]
    assert len(bank_findings) == 1
    assert bank_findings[0]["severity"] == "BLOCKER"


def test_bank_not_aadhaar_seeded_warning():
    profile = {"full_name": "Rajesh Kumar"}
    docs = [
        {
            "docType": "bank_passbook",
            "confirmed": True,
            "fields": {"account_holder_name": "Rajesh Kumar", "aadhaar_seeded": False},
        }
    ]
    res = check_mismatches(profile, docs)
    seeding_findings = [f for f in res["findings"] if f["field"] == "bank_aadhaar_seeding"]
    assert len(seeding_findings) == 1
    assert seeding_findings[0]["severity"] == "WARNING"


def test_income_cert_validity_valid():
    profile = {"full_name": "Rajesh Kumar"}
    ref_date = date(2026, 11, 27)
    docs = [
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "valid_until": "2027-03-31"},
        }
    ]
    res = check_mismatches(profile, docs, reference_date=ref_date)
    inc_findings = [f for f in res["findings"] if f["field"] == "income_validity"]
    assert len(inc_findings) == 1
    assert inc_findings[0]["severity"] == "OK"


def test_income_cert_validity_expired_is_blocker():
    profile = {"full_name": "Rajesh Kumar"}
    ref_date = date(2026, 11, 27)
    docs = [
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "valid_until": "2026-03-31"},
        }
    ]
    res = check_mismatches(profile, docs, reference_date=ref_date)
    inc_findings = [f for f in res["findings"] if f["field"] == "income_validity"]
    assert len(inc_findings) == 1
    assert inc_findings[0]["severity"] == "BLOCKER"


def test_income_cert_validity_expiring_soon_is_warning():
    profile = {"full_name": "Rajesh Kumar"}
    ref_date = date(2026, 11, 27)
    docs = [
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "valid_until": "2026-12-10"},
        }
    ]
    res = check_mismatches(profile, docs, reference_date=ref_date)
    inc_findings = [f for f in res["findings"] if f["field"] == "income_validity"]
    assert len(inc_findings) == 1
    assert inc_findings[0]["severity"] == "WARNING"


def test_caste_category_match():
    profile = {"full_name": "Rajesh Kumar", "category": "OBC"}
    docs = [
        {
            "docType": "caste_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "category": "OBC"},
        }
    ]
    res = check_mismatches(profile, docs)
    caste_findings = [f for f in res["findings"] if f["field"] == "caste_category"]
    assert len(caste_findings) == 1
    assert caste_findings[0]["severity"] == "OK"


def test_caste_category_mismatch_is_blocker():
    profile = {"full_name": "Rajesh Kumar", "category": "OBC"}
    docs = [
        {
            "docType": "caste_cert",
            "confirmed": True,
            "fields": {"full_name": "Rajesh Kumar", "category": "SC"},
        }
    ]
    res = check_mismatches(profile, docs)
    caste_findings = [f for f in res["findings"] if f["field"] == "caste_category"]
    assert len(caste_findings) == 1
    assert caste_findings[0]["severity"] == "BLOCKER"


def test_caste_category_missing_when_reserved():
    profile = {"full_name": "Rajesh Kumar", "category": "SC"}
    docs: List[Dict[str, Any]] = []
    res = check_mismatches(profile, docs)
    caste_findings = [f for f in res["findings"] if f["field"] == "caste_category"]
    assert len(caste_findings) == 1
    assert caste_findings[0]["severity"] == "BLOCKER"


def test_domicile_matches_and_mismatches():
    # Match
    profile_ok = {"full_name": "Rajesh Kumar", "domicile_state": "Maharashtra"}
    docs_ok = [
        {"docType": "domicile_cert", "confirmed": True, "fields": {"state": "Maharashtra"}}
    ]
    res_ok = check_mismatches(profile_ok, docs_ok)
    dom_ok = [f for f in res_ok["findings"] if f["field"] == "domicile"]
    assert len(dom_ok) == 1 and dom_ok[0]["severity"] == "OK"

    # Mismatch
    profile_bad = {"full_name": "Rajesh Kumar", "domicile_state": "Maharashtra"}
    docs_bad = [
        {"docType": "domicile_cert", "confirmed": True, "fields": {"state": "Gujarat"}}
    ]
    res_bad = check_mismatches(profile_bad, docs_bad)
    dom_bad = [f for f in res_bad["findings"] if f["field"] == "domicile"]
    assert len(dom_bad) == 1 and dom_bad[0]["severity"] == "BLOCKER"


def test_clean_profile_and_confirmed_documents():
    ref_date = date(2026, 11, 27)
    profile = {
        "full_name": "Rajesh Kumar",
        "father_name": "Ramesh Kumar",
        "mother_name": "Sunita Kumar",
        "date_of_birth": "2003-01-12",
        "gender": "Male",
        "category": "OBC",
        "domicile_state": "Maharashtra",
    }
    docs = [
        {
            "docType": "marksheet_10",
            "confirmed": True,
            "fields": {
                "full_name": "Rajesh Kumar",
                "father_name": "Ramesh Kumar",
                "mother_name": "Sunita Kumar",
                "date_of_birth": "12/01/2003",
                "gender": "M",
            },
        },
        {
            "docType": "income_cert",
            "confirmed": True,
            "fields": {
                "full_name": "Rajesh Kumar",
                "father_name": "Ramesh Kumar",
                "valid_until": "2027-03-31",
            },
        },
        {
            "docType": "caste_cert",
            "confirmed": True,
            "fields": {
                "full_name": "Rajesh Kumar",
                "category": "OBC",
            },
        },
        {
            "docType": "bank_passbook",
            "confirmed": True,
            "fields": {
                "account_holder_name": "Rajesh Kumar",
                "aadhaar_seeded": True,
            },
        },
        {
            "docType": "domicile_cert",
            "confirmed": True,
            "fields": {
                "state": "Maharashtra",
            },
        },
    ]
    res = check_mismatches(profile, docs, reference_date=ref_date)
    assert res["readyToApply"] is True
    assert res["blockerCount"] == 0
    assert res["warningCount"] == 0
    assert len(res["findings"]) > 0
    # Every finding should have contract required fields
    for f in res["findings"]:
        assert "id" in f
        assert f["severity"] in ("BLOCKER", "WARNING", "OK")
        assert "field" in f
        assert "docA" in f
        assert "valueA" in f
        assert "docB" in f
        assert "valueB" in f
        assert "plainExplanation" in f
        assert isinstance(f["fixSteps"], list)


# =============================================================================
# 6. Lambda Handler GET /mismatch Integration Test
# =============================================================================

def test_handler_get_mismatch():
    backend = InMemoryAwsBackend()
    p_repo = IdentityRepository(memory_backend=backend)
    d_repo = DocumentRepository(memory_backend=backend)

    user_id = "test-user-b3"
    # Seed user profile
    p_repo.put_profile(
        user_id,
        {
            "full_name": "Rajesh Kumar",
            "date_of_birth": "2003-01-12",
            "category": "General",
        },
    )

    # Seed a confirmed document with a DOB conflict
    backend.documents.setdefault(user_id, {})["doc-101"] = {
        "user_id": user_id,
        "doc_id": "doc-101",
        "docType": "marksheet_10",
        "status": "confirmed",
        "extractedFields": {
            "full_name": "Rajesh Kumar",
            "date_of_birth": "2003-01-20",  # Real conflict
        },
        "updatedAt": "2026-11-27T10:00:00Z",
    }

    event = {
        "rawPath": "/mismatch",
        "requestContext": {
            "http": {"method": "GET", "path": "/mismatch"},
            "authorizer": {"jwt": {"claims": {"sub": user_id}}},
        },
    }

    resp = handle_request(event, doc_repo=d_repo, profile_repo=p_repo)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["readyToApply"] is False
    assert body["blockerCount"] == 1
    assert any(f["field"] == "date_of_birth" and f["severity"] == "BLOCKER" for f in body["findings"])
