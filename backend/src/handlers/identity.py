"""Phase 1 Lambda handler: GET/PUT /profile, POST /consent, DELETE /me."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from shared.http import get_user_id, json_response, parse_json_body
from shared.phase1_repo import IdentityRepository
from shared.pii_logger import get_logger

logger = get_logger("yojana-saathi.identity")


def _get_cognito_username(event: Dict[str, Any]) -> Optional[str]:
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    return claims.get("cognito:username") or claims.get("username")


def handle_request(
    event: Dict[str, Any],
    repo: Optional[IdentityRepository] = None,
) -> Dict[str, Any]:
    """Route Phase 1 identity, profile, consent, and erasure requests."""
    repository = repo or IdentityRepository()
    http_ctx = event.get("requestContext", {}).get("http", {})
    method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    path = (http_ctx.get("path") or event.get("rawPath") or event.get("path") or "").rstrip("/")
    request_id = event.get("requestContext", {}).get("requestId")
    user_id = get_user_id(event)

    try:
        if path.endswith("/profile"):
            if method == "GET":
                result = repository.get_profile(user_id)
                logger.info("profile_fetched", user_id=user_id, request_id=request_id, exists=result["exists"])
                return json_response(200, result)

            if method == "PUT":
                body = parse_json_body(event)
                result = repository.put_profile(user_id, body)
                logger.info(
                    "profile_updated",
                    user_id=user_id,
                    request_id=request_id,
                    updated_keys=sorted(body.keys()),
                )
                return json_response(200, result)

        elif path.endswith("/consent") and method == "POST":
            body = parse_json_body(event)
            if "accepted" not in body:
                return json_response(400, {"error": "Field 'accepted' (boolean) is required."})
            consent = repository.record_consent(
                user_id=user_id,
                version=body.get("version"),
                accepted=bool(body["accepted"]),
                purposes=body.get("purposes"),
                language=str(body.get("language", "en")),
            )
            logger.info(
                "consent_recorded",
                user_id=user_id,
                request_id=request_id,
                version=consent.get("accepted_version"),
                accepted=consent.get("accepted"),
            )
            return json_response(201, {"user_id": user_id, "consent": consent})

        elif path.endswith("/me") and method == "DELETE":
            result = repository.hard_delete_user(
                user_id=user_id,
                cognito_username=_get_cognito_username(event),
            )
            logger.info(
                "user_hard_deleted",
                user_id=user_id,
                request_id=request_id,
                summary=result["summary"],
            )
            return json_response(200, result)

        return json_response(404, {"error": f"Route not found: {method} {path}"})

    except ValueError as exc:
        logger.warning("validation_error", user_id=user_id, request_id=request_id, reason=str(exc))
        return json_response(400, {"error": str(exc)})
    except json.JSONDecodeError:
        logger.warning("invalid_json_body", user_id=user_id, request_id=request_id)
        return json_response(400, {"error": "Invalid JSON request body."})
    except Exception as exc:
        logger.error("internal_error", user_id=user_id, request_id=request_id, error_type=type(exc).__name__)
        return json_response(500, {"error": "Internal server error."})


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda entrypoint."""
    return handle_request(event)
