"""Unit tests for Phase 1 endpoints: GET/PUT /profile, POST /consent, DELETE /me."""

from __future__ import annotations

import json

from handlers.identity import handle_request
from shared.phase1_repo import IdentityRepository, InMemoryAwsBackend


def _make_event(method: str, path: str, body=None, sub: str = "user-sub-001", username: str = "student@example.in"):
    return {
        "requestContext": {
            "requestId": "req-test-1",
            "http": {"method": method, "path": path},
            "authorizer": {
                "jwt": {
                    "claims": {
                        "sub": sub,
                        "cognito:username": username,
                    }
                }
            },
        },
        "body": json.dumps(body) if body is not None else None,
    }


def test_get_and_put_profile_roundtrip():
    mem = InMemoryAwsBackend()
    repo = IdentityRepository(memory_backend=mem)

    # Empty initially
    res_get = handle_request(_make_event("GET", "/profile"), repo=repo)
    assert res_get["statusCode"] == 200
    body_get = json.loads(res_get["body"])
    assert body_get["exists"] is False
    assert body_get["profile"] == {}

    # Upsert profile
    res_put = handle_request(
        _make_event(
            "PUT",
            "/profile",
            {
                "full_name": "Sneha Kulkarni",
                "domicile_state": "Maharashtra",
                "category": "OBC",
                "annual_family_income_inr": 120000,
                "preferred_language": "mr",
            },
        ),
        repo=repo,
    )
    assert res_put["statusCode"] == 200
    body_put = json.loads(res_put["body"])
    assert body_put["exists"] is True
    assert body_put["profile"]["full_name"] == "Sneha Kulkarni"
    assert body_put["profile"]["preferred_language"] == "mr"

    # Fetch again confirms persistence
    res_get2 = handle_request(_make_event("GET", "/profile"), repo=repo)
    assert json.loads(res_get2["body"])["profile"]["category"] == "OBC"


def test_put_profile_rejects_aadhaar_number_and_forbidden_fields():
    mem = InMemoryAwsBackend()
    repo = IdentityRepository(memory_backend=mem)

    res_forbidden = handle_request(
        _make_event("PUT", "/profile", {"aadhaar_number": "123456789012"}),
        repo=repo,
    )
    assert res_forbidden["statusCode"] == 400

    res_embedded = handle_request(
        _make_event("PUT", "/profile", {"college_name": "COEP 1234 5678 9012"}),
        repo=repo,
    )
    assert res_embedded["statusCode"] == 400


def test_post_consent_is_versioned_and_writes_ttl_event():
    mem = InMemoryAwsBackend()
    repo = IdentityRepository(memory_backend=mem)

    res1 = handle_request(
        _make_event("POST", "/consent", {"version": "2026.1", "accepted": True, "language": "hi"}),
        repo=repo,
    )
    assert res1["statusCode"] == 201
    consent1 = json.loads(res1["body"])["consent"]
    assert consent1["accepted"] is True
    assert consent1["accepted_version"] == "2026.1"
    assert len(consent1["history"]) == 1

    # Record a newer version
    res2 = handle_request(
        _make_event("POST", "/consent", {"version": "2026.2", "accepted": True, "language": "mr"}),
        repo=repo,
    )
    assert res2["statusCode"] == 201
    consent2 = json.loads(res2["body"])["consent"]
    assert consent2["accepted_version"] == "2026.2"
    assert len(consent2["history"]) == 2

    # Verify EventsTable TTL entry exists
    user_events = mem.events["user-sub-001"]
    assert len(user_events) == 2
    for ev in user_events.values():
        assert ev["event_type"] == "CONSENT_RECORDED"
        assert isinstance(ev["expires_at"], int) and ev["expires_at"] > 0


def test_delete_me_hard_deletes_across_all_tables_and_s3():
    mem = InMemoryAwsBackend()
    repo = IdentityRepository(memory_backend=mem)
    uid = "user-sub-erase"
    other_uid = "user-sub-other"

    # Seed user data across Users, Documents, Applications, Events, and S3
    handle_request(_make_event("PUT", "/profile", {"full_name": "Rahul More"}, sub=uid), repo=repo)
    handle_request(_make_event("POST", "/consent", {"version": "2026.1", "accepted": True}, sub=uid), repo=repo)
    mem.documents[uid] = {
        "doc-1": {"user_id": uid, "doc_id": "doc-1", "doc_type": "income_certificate", "expires_at": 9999999999},
        "doc-2": {"user_id": uid, "doc_id": "doc-2", "doc_type": "marksheet", "expires_at": 9999999999},
    }
    mem.applications[uid] = {
        "app-1": {"user_id": uid, "application_id": "app-1", "scheme_id": "mahadbt_post_matric_sc"},
    }
    mem.s3_objects[f"users/{uid}/income_certificate.pdf"] = b"%PDF-1.4"
    mem.s3_objects[f"users/{uid}/marksheet.jpg"] = b"\xff\xd8\xff"

    # Seed another user's data to confirm isolation
    handle_request(_make_event("PUT", "/profile", {"full_name": "Other Student"}, sub=other_uid), repo=repo)
    mem.s3_objects[f"users/{other_uid}/income.pdf"] = b"%PDF-1.4"

    # Execute DELETE /me
    res_del = handle_request(_make_event("DELETE", "/me", sub=uid, username="rahul@example.in"), repo=repo)
    assert res_del["statusCode"] == 200
    payload = json.loads(res_del["body"])
    assert payload["deleted"] is True
    assert payload["summary"] == {
        "users_deleted": 1,
        "documents_deleted": 2,
        "applications_deleted": 1,
        "events_deleted": 1,
        "s3_objects_deleted": 2,
        "cognito_deleted": True,
    }

    # Verify target user is completely wiped
    assert uid not in mem.users
    assert uid not in mem.documents
    assert uid not in mem.applications
    assert uid not in mem.events
    assert not any(k.startswith(f"users/{uid}/") for k in mem.s3_objects)

    # Verify other user is untouched
    assert other_uid in mem.users
    assert f"users/{other_uid}/income.pdf" in mem.s3_objects
