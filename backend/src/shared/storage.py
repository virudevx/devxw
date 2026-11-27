"""Data loading and persistence abstraction (DynamoDB + local JSON store fallback).

Supports seamless execution both inside AWS Lambda (using DynamoDB) and in local
development / unit tests (using an in-memory or file-backed store).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_schemes() -> List[Dict[str, Any]]:
    """Load all scholarship scheme definitions from JSON files in data/schemes."""
    schemes_dir = DATA_DIR / "schemes"
    schemes: List[Dict[str, Any]] = []
    if not schemes_dir.exists():
        return schemes
    for path in sorted(schemes_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
            if isinstance(payload, list):
                schemes.extend(payload)
            elif isinstance(payload, dict) and "schemes" in payload:
                schemes.extend(payload["schemes"])
            elif isinstance(payload, dict):
                schemes.append(payload)
    return schemes


def load_portals() -> List[Dict[str, Any]]:
    """Load all portal adapter definitions from data/portals."""
    portals_dir = DATA_DIR / "portals"
    portals: List[Dict[str, Any]] = []
    if not portals_dir.exists():
        return portals
    for path in sorted(portals_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            portals.append(json.load(fh))
    return portals


def load_knowledge_base() -> List[Dict[str, Any]]:
    """Load curated official troubleshooting entries from data/knowledge_base."""
    kb_dir = DATA_DIR / "knowledge_base"
    entries: List[Dict[str, Any]] = []
    if not kb_dir.exists():
        return entries
    for path in sorted(kb_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
            if isinstance(payload, list):
                entries.extend(payload)
            elif isinstance(payload, dict) and "entries" in payload:
                entries.extend(payload["entries"])
    return entries


class StateStore:
    """Repository wrapping DynamoDB MainTable with a local JSON file fallback."""

    def __init__(self, local_file: Optional[Path] = None) -> None:
        self.table_name = os.environ.get("TABLE_NAME")
        self._table = None
        if self.table_name and os.environ.get("USE_LOCAL_STORE") != "1":
            try:
                import boto3  # type: ignore

                dynamodb = boto3.resource("dynamodb")
                self._table = dynamodb.Table(self.table_name)
            except Exception:
                self._table = None

        self.local_file = local_file or (
            Path(__file__).resolve().parents[2] / ".local_state.json"
        )
        if self._table is None and not self.local_file.exists():
            self._write_local({"items": {}})

    def _read_local(self) -> Dict[str, Any]:
        if not self.local_file.exists():
            return {"items": {}}
        with self.local_file.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_local(self, data: Dict[str, Any]) -> None:
        self.local_file.parent.mkdir(parents=True, exist_ok=True)
        with self.local_file.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)

    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Insert or replace an item keyed by PK and SK."""
        if self._table is not None:
            self._table.put_item(Item=item)
            return item
        data = self._read_local()
        key = f"{item['PK']}::{item['SK']}"
        data["items"][key] = item
        self._write_local(data)
        return item

    def get_item(self, pk: str, sk: str) -> Optional[Dict[str, Any]]:
        """Fetch a single item by PK and SK."""
        if self._table is not None:
            resp = self._table.get_item(Key={"PK": pk, "SK": sk})
            return resp.get("Item")
        data = self._read_local()
        return data["items"].get(f"{pk}::{sk}")

    def query_prefix(self, pk: str, sk_prefix: str) -> List[Dict[str, Any]]:
        """Query items sharing a PK where SK starts with sk_prefix."""
        if self._table is not None:
            from boto3.dynamodb.conditions import Key  # type: ignore

            resp = self._table.query(
                KeyConditionExpression=Key("PK").eq(pk)
                & Key("SK").begins_with(sk_prefix)
            )
            return resp.get("Items", [])
        data = self._read_local()
        results: List[Dict[str, Any]] = []
        for item in data["items"].values():
            if item.get("PK") == pk and str(item.get("SK", "")).startswith(sk_prefix):
                results.append(item)
        return results

    def scan_prefix(self, sk_prefix: str) -> List[Dict[str, Any]]:
        """Scan items where SK starts with sk_prefix (used by scheduled reminder job)."""
        if self._table is not None:
            from boto3.dynamodb.conditions import Attr  # type: ignore

            resp = self._table.scan(
                FilterExpression=Attr("SK").begins_with(sk_prefix)
            )
            return resp.get("Items", [])
        data = self._read_local()
        return [
            item
            for item in data["items"].values()
            if str(item.get("SK", "")).startswith(sk_prefix)
        ]
