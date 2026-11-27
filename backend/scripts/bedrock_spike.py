"""Bedrock Claude Vision Spike Script (Step B2).

Sends a synthetic marksheet PNG image to Amazon Bedrock (Claude Vision),
prints strict JSON extraction output, token counts, and estimated cost per call.

Usage:
  python backend/scripts/bedrock_spike.py --region ap-south-1
  python backend/scripts/bedrock_spike.py --dry-run
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import struct
import zlib
from typing import Any, Dict

DEFAULT_MODEL_ID = os.environ.get(
    "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"
)
MAX_OUTPUT_TOKENS = 512

# Approximate Claude 3.5 Sonnet on-demand pricing (USD per 1M tokens)
INPUT_COST_PER_M = 3.00
OUTPUT_COST_PER_M = 15.00


def build_synthetic_marksheet_png() -> bytes:
    """Create a tiny valid PNG in memory for spike connectivity testing."""
    width, height = 64, 32
    rows = []
    for _ in range(height):
        rows.append(b"\x00" + (b"\xff\xff\xff\xff" * width))
    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def run_spike(region: str, model_id: str, dry_run: bool = False) -> Dict[str, Any]:
    """Execute the Bedrock Vision spike and return JSON + cost metrics."""
    prompt = (
        "You are reading a student's marksheet_12 image. "
        "Return ONLY valid JSON with keys: name, date_of_birth, father_name, "
        "mother_name, issuer, issue_date, percentage, language. "
        "Return null for any unreadable field and NEVER guess."
    )

    if dry_run:
        sample = {
            "name": None,
            "date_of_birth": None,
            "father_name": None,
            "mother_name": None,
            "issuer": None,
            "issue_date": None,
            "percentage": None,
            "language": None,
        }
        return {
            "dry_run": True,
            "region": region,
            "model_id": model_id,
            "extracted": sample,
            "usage": {"input_tokens": 950, "output_tokens": 90},
            "estimated_cost_usd": round(
                (950 / 1_000_000) * INPUT_COST_PER_M + (90 / 1_000_000) * OUTPUT_COST_PER_M,
                6,
            ),
        }

    import boto3  # type: ignore

    client = boto3.client("bedrock-runtime", region_name=region)
    png_bytes = build_synthetic_marksheet_png()
    body = json.dumps(
        {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": MAX_OUTPUT_TOKENS,
            "temperature": 0,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": base64.b64encode(png_bytes).decode("ascii"),
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        }
    )
    resp = client.invoke_model(modelId=model_id, body=body)
    payload = json.loads(resp["body"].read())
    usage = payload.get("usage", {})
    in_tok = int(usage.get("input_tokens", 0))
    out_tok = int(usage.get("output_tokens", 0))
    cost = (in_tok / 1_000_000) * INPUT_COST_PER_M + (out_tok / 1_000_000) * OUTPUT_COST_PER_M
    return {
        "dry_run": False,
        "region": region,
        "model_id": model_id,
        "raw_text": payload["content"][0]["text"],
        "usage": usage,
        "estimated_cost_usd": round(cost, 6),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Bedrock Claude Vision spike for Yojana Saathi")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "ap-south-1"))
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    result = run_spike(args.region, args.model_id, dry_run=args.dry_run)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
