"""Step B3 Lambda handler: GET /mismatch."""

from __future__ import annotations

from typing import Any, Dict, Optional

from shared.doc_repo import DocumentRepository
from shared.http import get_user_id, json_response
from shared.mismatch import check_mismatches
from shared.phase1_repo import IdentityRepository
from shared.pii_logger import get_logger

logger = get_logger("yojana-saathi.mismatch")


def handle_request(
    event: Dict[str, Any],
    doc_repo: Optional[DocumentRepository] = None,
    profile_repo: Optional[IdentityRepository] = None,
) -> Dict[str, Any]:
    """Execute deterministic cross-document mismatch check for the current user."""
    http_ctx = event.get("requestContext", {}).get("http", {})
    method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    path = (http_ctx.get("path") or event.get("rawPath") or event.get("path") or "").rstrip("/")
    request_id = event.get("requestContext", {}).get("requestId")
    user_id = get_user_id(event)

    if method != "GET":
        return json_response(405, {"error": f"Method {method} not allowed on /mismatch"})

    d_repo = doc_repo or DocumentRepository()
    p_repo = profile_repo or IdentityRepository()

    try:
        profile_resp = p_repo.get_profile(user_id) or {}
        profile = profile_resp.get("profile") if isinstance(profile_resp.get("profile"), dict) else profile_resp
        documents = d_repo.list_documents(user_id)

        result = check_mismatches(profile=profile, documents=documents)
        logger.info(
            "mismatch_checked",
            user_id=user_id,
            request_id=request_id,
            blockers=result["blockerCount"],
            warnings=result["warningCount"],
            ready_to_apply=result["readyToApply"],
        )
        return json_response(200, result)
    except Exception as exc:
        logger.error(
            "mismatch_error",
            user_id=user_id,
            request_id=request_id,
            error_type=type(exc).__name__,
        )
        return json_response(500, {"error": "Internal server error during mismatch check."})


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda entrypoint."""
    return handle_request(event)
