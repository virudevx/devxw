"""S3 ObjectCreated Lambda handler for Step B2 document extraction."""

from __future__ import annotations

from typing import Any, Dict, Optional
from urllib.parse import unquote_plus

from shared.doc_repo import DocumentRepository, QuotaExceededError
from shared.pii_logger import get_logger

logger = get_logger("yojana-saathi.s3_extract")


def handle_s3_event(
    event: Dict[str, Any],
    repo: Optional[DocumentRepository] = None,
) -> Dict[str, Any]:
    """Process S3 ObjectCreated records and store unconfirmed extracted JSON."""
    repository = repo or DocumentRepository()
    processed = []
    errors = []

    for rec in event.get("Records", []):
        s3_info = rec.get("s3", {})
        raw_key = s3_info.get("object", {}).get("key", "")
        s3_key = unquote_plus(raw_key)
        mime_type = (
            "application/pdf"
            if s3_key.lower().endswith(".pdf")
            else "image/png"
            if s3_key.lower().endswith(".png")
            else "image/jpeg"
        )
        try:
            doc = repository.process_s3_upload(s3_key=s3_key, mime_type=mime_type)
            logger.info(
                "s3_document_extracted",
                doc_id=doc["docId"],
                doc_type=doc["docType"],
                status=doc["status"],
            )
            processed.append(doc["docId"])
        except QuotaExceededError as exc:
            logger.warning("s3_extract_quota_exceeded", reason=str(exc))
            errors.append({"key": s3_key, "error": str(exc)})
        except Exception as exc:
            logger.error("s3_extract_failed", error_type=type(exc).__name__)
            errors.append({"key": s3_key, "error": type(exc).__name__})

    return {"processed": processed, "errors": errors}


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda entrypoint."""
    return handle_s3_event(event)
