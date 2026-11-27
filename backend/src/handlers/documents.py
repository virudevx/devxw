"""Step B2 HTTP API Lambda handler: upload-url, list documents, confirm extraction."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from shared.doc_repo import DocumentRepository, QuotaExceededError
from shared.http import get_user_id, json_response, parse_json_body
from shared.pii_logger import get_logger

logger = get_logger("yojana-saathi.documents")


def handle_request(
    event: Dict[str, Any],
    repo: Optional[DocumentRepository] = None,
) -> Dict[str, Any]:
    """Route /documents/upload-url, /documents, and /documents/{id}/confirm."""
    repository = repo or DocumentRepository()
    http_ctx = event.get("requestContext", {}).get("http", {})
    method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    path = (http_ctx.get("path") or event.get("rawPath") or event.get("path") or "").rstrip("/")
    request_id = event.get("requestContext", {}).get("requestId")
    user_id = get_user_id(event)

    try:
        if path.endswith("/documents/upload-url") and method == "POST":
            body = parse_json_body(event)
            res = repository.create_upload_url(
                user_id=user_id,
                doc_type=str(body.get("docType", "")),
                content_type=str(body.get("contentType", "")),
                file_size_bytes=int(body.get("fileSizeBytes", 0)),
            )
            logger.info(
                "upload_url_created",
                user_id=user_id,
                request_id=request_id,
                doc_type=body.get("docType"),
                doc_id=res["docId"],
            )
            return json_response(200, res)

        if path.endswith("/documents") and method == "GET":
            items = repository.list_documents(user_id)
            logger.info("documents_listed", user_id=user_id, request_id=request_id, count=len(items))
            return json_response(200, {"items": items, "nextToken": None})

        if "/documents/" in path and path.endswith("/confirm") and method == "POST":
            parts = path.split("/")
            doc_id = (event.get("pathParameters") or {}).get("id") or parts[-2]
            body = parse_json_body(event)
            confirmed = body.get("confirmedFields")
            if not isinstance(confirmed, dict):
                return json_response(400, {"error": "Field 'confirmedFields' (object) is required."})
            updated = repository.confirm_document(user_id, doc_id, confirmed)
            logger.info(
                "document_confirmed",
                user_id=user_id,
                request_id=request_id,
                doc_id=doc_id,
                doc_type=updated["docType"],
            )
            return json_response(200, updated)

        if path.endswith("/mismatch") and method == "GET":
            from handlers.mismatch import handle_request as handle_mismatch
            return handle_mismatch(event, doc_repo=repository)

        return json_response(404, {"error": f"Route not found: {method} {path}"})

    except QuotaExceededError as exc:
        logger.warning("quota_exceeded", user_id=user_id, request_id=request_id)
        return json_response(429, {"error": str(exc)})
    except KeyError as exc:
        return json_response(404, {"error": str(exc)})
    except (ValueError, TypeError) as exc:
        logger.warning("validation_error", user_id=user_id, request_id=request_id, reason=str(exc))
        return json_response(400, {"error": str(exc)})
    except json.JSONDecodeError:
        return json_response(400, {"error": "Invalid JSON request body."})
    except Exception as exc:
        logger.error("internal_error", user_id=user_id, request_id=request_id, error_type=type(exc).__name__)
        return json_response(500, {"error": "Internal server error."})


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda entrypoint."""
    return handle_request(event)
