"""Unit tests for Step B2: Document Vault, AI extraction, Aadhaar zero-storage, and quotas."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from handlers.documents import handle_request
from shared.doc_extractor import DocumentExtractor, build_extraction_prompt
from shared.doc_repo import DAILY_EXTRACTION_LIMIT, DocumentRepository
from shared.phase1_repo import InMemoryAwsBackend

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "docs"


def _make_event(method: str, path: str, body=None, user_id: str = "user-b2-001", path_params=None):
    return {
        "requestContext": {
            "requestId": "req-b2-test",
            "http": {"method": method, "path": path},
            "authorizer": {"jwt": {"claims": {"sub": user_id}}},
        },
        "pathParameters": path_params or {},
        "body": json.dumps(body) if body is not None else None,
    }


def test_upload_url_validation_and_per_user_prefix():
    mem = InMemoryAwsBackend()
    repo = DocumentRepository(memory_backend=mem)

    res = handle_request(
        _make_event(
            "POST",
            "/documents/upload-url",
            {"docType": "income_cert", "contentType": "image/jpeg", "fileSizeBytes": 204800},
        ),
        repo=repo,
    )
    assert res["statusCode"] == 200
    body = json.loads(res["body"])
    assert body["s3Key"].startswith("users/user-b2-001/income_cert/doc-")
    assert body["expiresInSeconds"] == 300

    # Reject > 5 MB
    res_big = handle_request(
        _make_event(
            "POST",
            "/documents/upload-url",
            {"docType": "income_cert", "contentType": "image/jpeg", "fileSizeBytes": 6 * 1024 * 1024},
        ),
        repo=repo,
    )
    assert res_big["statusCode"] == 400

    # Reject unsupported MIME type
    res_mime = handle_request(
        _make_event(
            "POST",
            "/documents/upload-url",
            {"docType": "income_cert", "contentType": "application/zip", "fileSizeBytes": 1000},
        ),
        repo=repo,
    )
    assert res_mime["statusCode"] == 400


@pytest.mark.parametrize(
    "fixture_name",
    [
        "aadhaar_masked.json",
        "marksheet_10.json",
        "marksheet_12.json",
        "income_cert.json",
        "caste_cert.json",
        "bank_passbook.json",
    ],
)
def test_extraction_works_on_all_6_synthetic_fixtures(fixture_name: str):
    fixture = json.loads((FIXTURES_DIR / fixture_name).read_text(encoding="utf-8"))
    extractor = DocumentExtractor()
    result = extractor.extract(
        doc_type=fixture["docType"],
        synthetic_text=fixture["syntheticText"],
    )
    fields = result["fields"]
    for key, expected_val in fixture["expected"].items():
        assert fields[key] == expected_val


def test_aadhaar_image_deleted_immediately_and_full_number_never_stored(caplog):
    mem = InMemoryAwsBackend()
    repo = DocumentRepository(memory_backend=mem)
    uid = "user-aadhaar-001"
    s3_key = f"users/{uid}/aadhaar_masked/doc-aad-1.jpg"
    mem.s3_objects[s3_key] = b"fake-jpeg-bytes"

    aadhaar_fixture = json.loads((FIXTURES_DIR / "aadhaar_masked.json").read_text(encoding="utf-8"))

    with caplog.at_level(logging.INFO):
        record = repo.process_s3_upload(
            s3_key=s3_key,
            synthetic_text=aadhaar_fixture["syntheticText"],
        )

    # 1. Uploaded Aadhaar object must be gone from S3 immediately
    assert s3_key not in mem.s3_objects

    # 2. Record starts as 'unconfirmed' with ONLY name, date_of_birth, last4_digits, language
    assert record["status"] == "unconfirmed"
    assert record["extractedFields"] == {
        "name": "Rajesh Kumar",
        "date_of_birth": "2004-06-15",
        "last4_digits": "4321",
        "language": "English",
    }

    # 3. Full 12-digit number must appear NOWHERE in DynamoDB or logs
    stored_json = json.dumps(mem.documents[uid])
    assert "9999 8888 4321" not in stored_json
    assert "999988884321" not in stored_json
    assert mem.documents[uid]["doc-aad-1"]["s3Key"] is None
    for log_rec in caplog.records:
        assert "9999 8888 4321" not in log_rec.message
        assert "999988884321" not in log_rec.message


def test_confirm_document_edits_and_rejects_full_aadhaar_number():
    mem = InMemoryAwsBackend()
    repo = DocumentRepository(memory_backend=mem)
    uid = "user-confirm-001"
    s3_key = f"users/{uid}/aadhaar_masked/doc-aad-2.jpg"
    mem.s3_objects[s3_key] = b"fake-bytes"
    repo.process_s3_upload(s3_key=s3_key, synthetic_text="Name: R. Kumar\nDOB: 2004-06-15\nlast4: 4321")

    # Reject full 12-digit Aadhaar number in confirm payload
    res_bad = handle_request(
        _make_event(
            "POST",
            "/documents/doc-aad-2/confirm",
            {"confirmedFields": {"name": "Rajesh Kumar 1234 5678 9012"}},
            user_id=uid,
            path_params={"id": "doc-aad-2"},
        ),
        repo=repo,
    )
    assert res_bad["statusCode"] == 400

    # Valid user confirmation transitions status to 'confirmed'
    res_ok = handle_request(
        _make_event(
            "POST",
            "/documents/doc-aad-2/confirm",
            {"confirmedFields": {"name": "Rajesh Kumar", "date_of_birth": "2004-06-15", "last4_digits": "4321"}},
            user_id=uid,
            path_params={"id": "doc-aad-2"},
        ),
        repo=repo,
    )
    assert res_ok["statusCode"] == 200
    body = json.loads(res_ok["body"])
    assert body["status"] == "confirmed"
    assert body["extractedFields"]["name"] == "Rajesh Kumar"


def test_daily_extraction_quota_enforced():
    mem = InMemoryAwsBackend()
    repo = DocumentRepository(memory_backend=mem)
    uid = "user-quota-001"

    for i in range(DAILY_EXTRACTION_LIMIT):
        repo.process_s3_upload(
            s3_key=f"users/{uid}/income_cert/doc-{i}.jpg",
            synthetic_text="Applicant Name: Rajesh Kumar\nAnnual Income: 140000",
        )

    with pytest.raises(Exception, match="Daily extraction limit"):
        repo.process_s3_upload(
            s3_key=f"users/{uid}/income_cert/doc-over.jpg",
            synthetic_text="Applicant Name: Rajesh Kumar",
        )


def test_prompt_builder_instructs_null_and_no_guessing():
    prompt = build_extraction_prompt("marksheet_12")
    assert "null" in prompt
    assert "NEVER guess" in prompt
