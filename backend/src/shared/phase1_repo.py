"""Repository for Phase 1 tables (Users, Documents, Applications, Events) and S3 Vault.

Supports both AWS (boto3 DynamoDB + S3 + Cognito) and an isolated in-memory backend
for fast deterministic unit tests and local execution.
"""

from __future__ import annotations

import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

AADHAAR_REGEX = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")

ALLOWED_PROFILE_FIELDS = {
    "full_name",
    "father_name",
    "mother_name",
    "date_of_birth",
    "gender",
    "email",
    "mobile",
    "domicile_state",
    "district",
    "pincode",
    "category",
    "annual_family_income_inr",
    "education_level",
    "college_name",
    "course_name",
    "academic_year",
    "previous_exam_percentage",
    "preferred_language",
    "bank_account_last4",
    "ifsc_code",
    "bank_name",
}

FORBIDDEN_PROFILE_FIELDS = {
    "aadhaar_number",
    "uid",
    "raw_aadhaar",
    "aadhaar_image",
    "image_base64",
    "portal_password",
    "password",
    "otp",
}


class InMemoryAwsBackend:
    """In-memory mock of DynamoDB tables and S3 bucket for testing and local dev."""

    def __init__(self) -> None:
        self.users: Dict[str, Dict[str, Any]] = {}
        self.documents: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.applications: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.events: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.s3_objects: Dict[str, bytes] = {}
        self.cognito_deleted: List[str] = []


class IdentityRepository:
    """Data access layer for student profile, versioned consent, and full account erasure."""

    def __init__(self, memory_backend: Optional[InMemoryAwsBackend] = None) -> None:
        self.users_table_name = os.environ.get("USERS_TABLE", "")
        self.documents_table_name = os.environ.get("DOCUMENTS_TABLE", "")
        self.applications_table_name = os.environ.get("APPLICATIONS_TABLE", "")
        self.events_table_name = os.environ.get("EVENTS_TABLE", "")
        self.vault_bucket = os.environ.get("VAULT_BUCKET", "")
        self.user_pool_id = os.environ.get("USER_POOL_ID", "")
        self.current_consent_version = os.environ.get("CONSENT_CURRENT_VERSION", "2026.1")
        self.event_retention_days = int(os.environ.get("EVENT_RETENTION_DAYS", "90"))

        use_aws = (
            memory_backend is None
            and bool(self.users_table_name)
            and os.environ.get("USE_LOCAL_STORE") != "1"
        )

        self._mem = memory_backend
        self._ddb = None
        self._s3 = None
        self._cognito = None

        if use_aws:
            import boto3  # type: ignore

            self._ddb = boto3.resource("dynamodb")
            self._s3 = boto3.client("s3")
            self._cognito = boto3.client("cognito-idp")
        elif self._mem is None:
            self._mem = InMemoryAwsBackend()

    # ------------------------------------------------------------------
    # Profile GET / PUT
    # ------------------------------------------------------------------
    def get_profile(self, user_id: str) -> Dict[str, Any]:
        """Fetch user profile and consent status."""
        if self._ddb is not None:
            table = self._ddb.Table(self.users_table_name)
            item = table.get_item(Key={"user_id": user_id}).get("Item")
        else:
            assert self._mem is not None
            item = self._mem.users.get(user_id)

        if not item:
            return {
                "user_id": user_id,
                "exists": False,
                "profile": {},
                "consent": {
                    "accepted": False,
                    "current_required_version": self.current_consent_version,
                    "accepted_version": None,
                    "history": [],
                },
            }

        return {
            "user_id": user_id,
            "exists": True,
            "profile": item.get("profile", {}),
            "consent": item.get(
                "consent",
                {
                    "accepted": False,
                    "current_required_version": self.current_consent_version,
                    "accepted_version": None,
                    "history": [],
                },
            ),
            "updated_at": item.get("updated_at"),
        }

    def put_profile(self, user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and upsert student profile fields while preserving consent state."""
        forbidden = FORBIDDEN_PROFILE_FIELDS.intersection(payload.keys())
        if forbidden:
            raise ValueError(f"Forbidden sensitive fields cannot be stored: {sorted(forbidden)}")

        clean_profile: Dict[str, Any] = {}
        for key in ALLOWED_PROFILE_FIELDS:
            if key in payload and payload[key] is not None:
                val = payload[key]
                if isinstance(val, str):
                    val = val.strip()
                    if AADHAAR_REGEX.search(val):
                        raise ValueError(
                            f"Field '{key}' contains a 12-digit Aadhaar-like number, which cannot be stored."
                        )
                clean_profile[key] = val

        now_iso = datetime.now(timezone.utc).isoformat()
        existing = self.get_profile(user_id)
        merged_profile = {**existing.get("profile", {}), **clean_profile}

        record = {
            "user_id": user_id,
            "profile": merged_profile,
            "consent": existing.get("consent")
            or {
                "accepted": False,
                "current_required_version": self.current_consent_version,
                "accepted_version": None,
                "history": [],
            },
            "updated_at": now_iso,
        }

        if self._ddb is not None:
            self._ddb.Table(self.users_table_name).put_item(Item=record)
        else:
            assert self._mem is not None
            self._mem.users[user_id] = record

        return self.get_profile(user_id)

    # ------------------------------------------------------------------
    # Versioned Consent (POST /consent)
    # ------------------------------------------------------------------
    def record_consent(
        self,
        user_id: str,
        version: Optional[str],
        accepted: bool,
        purposes: Optional[List[str]] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Persist versioned DPDP-aligned consent on user record + TTL audit event."""
        consent_version = (version or self.current_consent_version).strip()
        if not consent_version:
            raise ValueError("Consent version is required.")

        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        existing = self.get_profile(user_id)
        consent_state = existing.get("consent") or {
            "accepted": False,
            "current_required_version": self.current_consent_version,
            "accepted_version": None,
            "history": [],
        }

        history: List[Dict[str, Any]] = list(consent_state.get("history", []))
        entry = {
            "version": consent_version,
            "accepted": bool(accepted),
            "purposes": purposes
            or [
                "scholarship_eligibility_matching",
                "document_extraction_and_mismatch_check",
                "deadline_reminders_email",
            ],
            "language": language,
            "recorded_at": now_iso,
        }
        history.append(entry)

        updated_consent = {
            "accepted": bool(accepted),
            "current_required_version": self.current_consent_version,
            "accepted_version": consent_version if accepted else None,
            "history": history,
            "updated_at": now_iso,
        }

        user_record = {
            "user_id": user_id,
            "profile": existing.get("profile", {}),
            "consent": updated_consent,
            "updated_at": now_iso,
        }

        ttl_epoch = int(time.time()) + (self.event_retention_days * 86400)
        event_id = f"consent#{now_iso}#{uuid.uuid4().hex[:8]}"
        event_record = {
            "user_id": user_id,
            "event_id": event_id,
            "event_type": "CONSENT_RECORDED",
            "version": consent_version,
            "accepted": bool(accepted),
            "created_at": now_iso,
            "expires_at": ttl_epoch,
        }

        if self._ddb is not None:
            self._ddb.Table(self.users_table_name).put_item(Item=user_record)
            self._ddb.Table(self.events_table_name).put_item(Item=event_record)
        else:
            assert self._mem is not None
            self._mem.users[user_id] = user_record
            self._mem.events.setdefault(user_id, {})[event_id] = event_record

        return updated_consent

    # ------------------------------------------------------------------
    # Hard Delete Account & All Data (DELETE /me)
    # ------------------------------------------------------------------
    def hard_delete_user(
        self,
        user_id: str,
        cognito_username: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Hard-delete all user data across DynamoDB tables and S3 vault objects."""
        counts = {
            "users_deleted": 0,
            "documents_deleted": 0,
            "applications_deleted": 0,
            "events_deleted": 0,
            "s3_objects_deleted": 0,
            "cognito_deleted": False,
        }

        if self._ddb is not None:
            counts["users_deleted"] = self._delete_user_item_ddb(user_id)
            counts["documents_deleted"] = self._delete_partition_ddb(
                self.documents_table_name, user_id, "doc_id"
            )
            counts["applications_deleted"] = self._delete_partition_ddb(
                self.applications_table_name, user_id, "application_id"
            )
            counts["events_deleted"] = self._delete_partition_ddb(
                self.events_table_name, user_id, "event_id"
            )
            counts["s3_objects_deleted"] = self._delete_s3_prefix(f"users/{user_id}/")
            if self._cognito is not None and self.user_pool_id and cognito_username:
                try:
                    self._cognito.admin_delete_user(
                        UserPoolId=self.user_pool_id, Username=cognito_username
                    )
                    counts["cognito_deleted"] = True
                except Exception:
                    counts["cognito_deleted"] = False
        else:
            assert self._mem is not None
            if user_id in self._mem.users:
                del self._mem.users[user_id]
                counts["users_deleted"] = 1
            counts["documents_deleted"] = len(self._mem.documents.pop(user_id, {}))
            counts["applications_deleted"] = len(self._mem.applications.pop(user_id, {}))
            counts["events_deleted"] = len(self._mem.events.pop(user_id, {}))

            prefix = f"users/{user_id}/"
            keys_to_delete = [k for k in self._mem.s3_objects if k.startswith(prefix)]
            for key in keys_to_delete:
                del self._mem.s3_objects[key]
            counts["s3_objects_deleted"] = len(keys_to_delete)

            if cognito_username:
                self._mem.cognito_deleted.append(cognito_username)
                counts["cognito_deleted"] = True

        return {
            "deleted": True,
            "user_id": user_id,
            "summary": counts,
        }

    def _delete_user_item_ddb(self, user_id: str) -> int:
        table = self._ddb.Table(self.users_table_name)
        resp = table.delete_item(Key={"user_id": user_id}, ReturnValues="ALL_OLD")
        return 1 if resp.get("Attributes") else 0

    def _delete_partition_ddb(self, table_name: str, user_id: str, sort_key: str) -> int:
        from boto3.dynamodb.conditions import Key  # type: ignore

        table = self._ddb.Table(table_name)
        deleted = 0
        last_key = None
        while True:
            kwargs: Dict[str, Any] = {
                "KeyConditionExpression": Key("user_id").eq(user_id),
                "ProjectionExpression": f"user_id, {sort_key}",
            }
            if last_key:
                kwargs["ExclusiveStartKey"] = last_key
            resp = table.query(**kwargs)
            items = resp.get("Items", [])
            if items:
                with table.batch_writer() as batch:
                    for item in items:
                        batch.delete_item(
                            Key={"user_id": item["user_id"], sort_key: item[sort_key]}
                        )
                        deleted += 1
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
        return deleted

    def _delete_s3_prefix(self, prefix: str) -> int:
        if not self._s3 or not self.vault_bucket:
            return 0
        deleted = 0
        paginator = self._s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.vault_bucket, Prefix=prefix):
            objs = [{"Key": obj["Key"]} for obj in page.get("Contents", [])]
            if objs:
                self._s3.delete_objects(
                    Bucket=self.vault_bucket, Delete={"Objects": objs}
                )
                deleted += len(objs)
        return deleted
