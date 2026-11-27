"""Document Vault Repository (Step B2).

Manages:
- Presigned S3 PUT URLs under per-user prefixes with strict size & MIME limits
- Daily per-user extraction quota tracking
- Immediate deletion of Aadhaar objects from S3 after in-memory extraction
- Document records in DocumentsTable (status: 'unconfirmed' -> 'confirmed', TTL enabled)
"""

from __future__ import annotations

import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from shared.doc_extractor import AADHAAR_FULL_REGEX, SUPPORTED_DOC_TYPES, DocumentExtractor
from shared.phase1_repo import InMemoryAwsBackend

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
DAILY_EXTRACTION_LIMIT = int(os.environ.get("DAILY_EXTRACTION_LIMIT", "20"))
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "application/pdf": "pdf",
}
FORBIDDEN_AADHAAR_CONFIRM_KEYS = {"aadhaar_number", "uid", "full_number", "s3_key", "s3Key", "image_base64"}


class QuotaExceededError(Exception):
    """Raised when a user exceeds the daily extraction limit."""


class DocumentRepository:
    """Data access and extraction orchestration for the Document Vault."""

    def __init__(
        self,
        memory_backend: Optional[InMemoryAwsBackend] = None,
        extractor: Optional[DocumentExtractor] = None,
    ) -> None:
        self.documents_table_name = os.environ.get("DOCUMENTS_TABLE", "")
        self.events_table_name = os.environ.get("EVENTS_TABLE", "")
        self.vault_bucket = os.environ.get("VAULT_BUCKET", "")
        self.kms_key_id = os.environ.get("VAULT_KMS_KEY_ID", "")
        self.doc_retention_days = int(os.environ.get("DOCUMENT_RETENTION_DAYS", "365"))
        self.extractor = extractor or DocumentExtractor()

        use_aws = (
            memory_backend is None
            and bool(self.documents_table_name)
            and os.environ.get("USE_LOCAL_STORE") != "1"
        )

        self._mem = memory_backend
        self._ddb = None
        self._s3 = None

        if use_aws:
            import boto3  # type: ignore

            self._ddb = boto3.resource("dynamodb")
            self._s3 = boto3.client("s3")
        elif self._mem is None:
            self._mem = InMemoryAwsBackend()

    def create_upload_url(
        self,
        user_id: str,
        doc_type: str,
        content_type: str,
        file_size_bytes: int,
    ) -> Dict[str, Any]:
        """Validate upload request and return a presigned PUT URL under users/{user_id}/."""
        if doc_type not in SUPPORTED_DOC_TYPES:
            raise ValueError(f"Unsupported docType '{doc_type}'.")
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise ValueError("Only image/jpeg, image/png, and application/pdf are allowed.")
        if not isinstance(file_size_bytes, int) or file_size_bytes <= 0 or file_size_bytes > MAX_FILE_SIZE_BYTES:
            raise ValueError(f"fileSizeBytes must be between 1 and {MAX_FILE_SIZE_BYTES}.")

        doc_id = f"doc-{uuid.uuid4().hex[:12]}"
        ext = ALLOWED_CONTENT_TYPES[content_type]
        s3_key = f"users/{user_id}/{doc_type}/{doc_id}.{ext}"
        expires_in = 300

        if self._s3 is not None and self.vault_bucket:
            params: Dict[str, Any] = {
                "Bucket": self.vault_bucket,
                "Key": s3_key,
                "ContentType": content_type,
            }
            if self.kms_key_id:
                params["ServerSideEncryption"] = "aws:kms"
                params["SSEKMSKeyId"] = self.kms_key_id
            upload_url = self._s3.generate_presigned_url(
                ClientMethod="put_object",
                Params=params,
                ExpiresIn=expires_in,
            )
        else:
            upload_url = f"https://mock-s3.local/{s3_key}"

        return {
            "docId": doc_id,
            "uploadUrl": upload_url,
            "s3Key": s3_key,
            "expiresInSeconds": expires_in,
        }

    def check_and_increment_daily_quota(self, user_id: str) -> int:
        """Enforce per-user daily extraction limit; returns updated count for today."""
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        event_id = f"quota#{today_str}"
        ttl_epoch = int(time.time()) + (2 * 86400)

        if self._ddb is not None:
            table = self._ddb.Table(self.events_table_name)
            item = table.get_item(Key={"user_id": user_id, "event_id": event_id}).get("Item")
            current = int(item.get("count", 0)) if item else 0
            if current >= DAILY_EXTRACTION_LIMIT:
                raise QuotaExceededError(
                    f"Daily extraction limit ({DAILY_EXTRACTION_LIMIT}) reached. Try again tomorrow."
                )
            new_count = current + 1
            table.put_item(
                Item={
                    "user_id": user_id,
                    "event_id": event_id,
                    "event_type": "DAILY_EXTRACTION_QUOTA",
                    "count": new_count,
                    "expires_at": ttl_epoch,
                }
            )
            return new_count

        assert self._mem is not None
        user_events = self._mem.events.setdefault(user_id, {})
        current = int(user_events.get(event_id, {}).get("count", 0))
        if current >= DAILY_EXTRACTION_LIMIT:
            raise QuotaExceededError(
                f"Daily extraction limit ({DAILY_EXTRACTION_LIMIT}) reached. Try again tomorrow."
            )
        new_count = current + 1
        user_events[event_id] = {
            "user_id": user_id,
            "event_id": event_id,
            "event_type": "DAILY_EXTRACTION_QUOTA",
            "count": new_count,
            "expires_at": ttl_epoch,
        }
        return new_count

    def process_s3_upload(
        self,
        s3_key: str,
        synthetic_text: Optional[str] = None,
        mime_type: str = "image/jpeg",
    ) -> Dict[str, Any]:
        """Process an uploaded object from S3, extract JSON, and enforce Aadhaar deletion."""
        parts = s3_key.split("/")
        if len(parts) < 4 or parts[0] != "users":
            raise ValueError(f"Invalid vault S3 key format: {s3_key}")
        user_id = parts[1]
        doc_type = parts[2]
        filename = parts[3]
        doc_id = filename.rsplit(".", 1)[0]

        self.check_and_increment_daily_quota(user_id)

        file_bytes: Optional[bytes] = None
        try:
            if self._s3 is not None and self.vault_bucket:
                obj = self._s3.get_object(Bucket=self.vault_bucket, Key=s3_key)
                file_bytes = obj["Body"].read()
            elif self._mem is not None:
                file_bytes = self._mem.s3_objects.get(s3_key)

            extraction = self.extractor.extract(
                doc_type=doc_type,
                file_bytes=file_bytes,
                mime_type=mime_type,
                synthetic_text=synthetic_text,
            )
        finally:
            # Drop image buffer reference immediately
            file_bytes = None
            # AADHAAR RULE: immediately delete Aadhaar image from S3 after extraction
            if doc_type == "aadhaar_masked":
                self._delete_s3_object(s3_key)

        now_iso = datetime.now(timezone.utc).isoformat()
        ttl_epoch = int(time.time()) + (self.doc_retention_days * 86400)
        record: Dict[str, Any] = {
            "user_id": user_id,
            "doc_id": doc_id,
            "docType": doc_type,
            "status": "unconfirmed",
            "extractedFields": extraction["fields"],
            "provider": extraction["provider"],
            # Never store an S3 key for Aadhaar
            "s3Key": None if doc_type == "aadhaar_masked" else s3_key,
            "updatedAt": now_iso,
            "expires_at": ttl_epoch,
        }

        if self._ddb is not None:
            self._ddb.Table(self.documents_table_name).put_item(Item=record)
        else:
            assert self._mem is not None
            self._mem.documents.setdefault(user_id, {})[doc_id] = record

        return self._to_api_record(record)

    def list_documents(self, user_id: str) -> List[Dict[str, Any]]:
        """List all document records for a user."""
        if self._ddb is not None:
            from boto3.dynamodb.conditions import Key  # type: ignore

            resp = self._ddb.Table(self.documents_table_name).query(
                KeyConditionExpression=Key("user_id").eq(user_id)
            )
            items = resp.get("Items", [])
        else:
            assert self._mem is not None
            items = list(self._mem.documents.get(user_id, {}).values())

        return [self._to_api_record(item) for item in items]

    def confirm_document(
        self,
        user_id: str,
        doc_id: str,
        confirmed_fields: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Confirm or edit extracted document fields; enforces Aadhaar zero-storage rule."""
        forbidden = FORBIDDEN_AADHAAR_CONFIRM_KEYS.intersection(confirmed_fields.keys())
        if forbidden:
            raise ValueError(f"Forbidden sensitive keys cannot be saved: {sorted(forbidden)}")

        for k, v in confirmed_fields.items():
            if isinstance(v, str) and AADHAAR_FULL_REGEX.search(v):
                raise ValueError(
                    f"Field '{k}' contains a 12-digit Aadhaar-like number, which cannot be stored."
                )

        if self._ddb is not None:
            table = self._ddb.Table(self.documents_table_name)
            existing = table.get_item(Key={"user_id": user_id, "doc_id": doc_id}).get("Item")
        else:
            assert self._mem is not None
            existing = self._mem.documents.get(user_id, {}).get(doc_id)

        if not existing:
            raise KeyError(f"Document '{doc_id}' not found.")

        doc_type = existing["docType"]
        if doc_type == "aadhaar_masked":
            # Keep only name, date_of_birth, last4_digits, language
            allowed = {"name", "date_of_birth", "last4_digits", "language"}
            clean_fields = {
                k: v for k, v in confirmed_fields.items() if k in allowed
            }
            if clean_fields.get("last4_digits"):
                digits = re.sub(r"\D", "", str(clean_fields["last4_digits"]))
                clean_fields["last4_digits"] = digits[-4:] if len(digits) >= 4 else None
            existing["s3Key"] = None
        else:
            clean_fields = {**existing.get("extractedFields", {}), **confirmed_fields}

        existing["extractedFields"] = clean_fields
        existing["status"] = "confirmed"
        existing["updatedAt"] = datetime.now(timezone.utc).isoformat()

        if self._ddb is not None:
            self._ddb.Table(self.documents_table_name).put_item(Item=existing)
        else:
            assert self._mem is not None
            self._mem.documents[user_id][doc_id] = existing

        return self._to_api_record(existing)

    def _delete_s3_object(self, s3_key: str) -> None:
        if self._s3 is not None and self.vault_bucket:
            self._s3.delete_object(Bucket=self.vault_bucket, Key=s3_key)
        elif self._mem is not None:
            self._mem.s3_objects.pop(s3_key, None)

    @staticmethod
    def _to_api_record(item: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "docId": item["doc_id"],
            "docType": item["docType"],
            "status": item["status"],
            "extractedFields": item.get("extractedFields", {}),
            "updatedAt": item.get("updatedAt", ""),
        }
