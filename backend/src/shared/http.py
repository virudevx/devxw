"""HTTP API Gateway v2 event parsing and JSON response helpers."""

from __future__ import annotations

import json
from typing import Any, Dict


def get_user_id(event: Dict[str, Any]) -> str:
    """Extract authenticated Cognito sub or local demo user header."""
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    if claims.get("sub"):
        return str(claims["sub"])
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    return headers.get("x-demo-user", "demo-student-001")


def parse_json_body(event: Dict[str, Any]) -> Dict[str, Any]:
    """Parse JSON body safely from API Gateway event."""
    raw = event.get("body")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def json_response(status_code: int, body: Any) -> Dict[str, Any]:
    """Build standard API Gateway HTTP API JSON response with CORS headers."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Authorization,Content-Type,X-Language,X-Demo-User",
            "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
        },
        "body": json.dumps(body, ensure_ascii=False, default=str),
    }
