"""Curated Official Sources Assistant.

HARD RULE: Answers 'my application has problem X' ONLY from curated official sources
with clickable links. Never hallucinates portal rules or invents unverified fixes.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


OFFICIAL_HELPDESK_FALLBACK = [
    {
        "title": "MahaDBT Official Portal & Helpdesk",
        "url": "https://mahadbt.maharashtra.gov.in/",
    },
    {
        "title": "National Scholarship Portal (NSP) Official Portal",
        "url": "https://scholarships.gov.in/",
    },
]


def _tokenize(text: str) -> List[str]:
    return [tok for tok in re.findall(r"[a-z0-9]+", text.lower()) if len(tok) > 1]


def retrieve_curated_entries(
    query: str,
    kb_entries: List[Dict[str, Any]],
    portal_filter: Optional[str] = None,
    top_k: int = 3,
) -> List[Dict[str, Any]]:
    """Rank curated knowledge-base entries against the student's problem query."""
    query_tokens = set(_tokenize(query))
    if not query_tokens:
        return []

    scored: List[tuple[float, Dict[str, Any]]] = []
    for entry in kb_entries:
        if portal_filter and entry.get("portal_id") not in {portal_filter, "all"}:
            continue

        haystack_parts = [
            entry.get("title", ""),
            entry.get("problem_summary", ""),
            " ".join(entry.get("keywords", [])),
            " ".join(entry.get("symptoms", [])),
        ]
        entry_tokens = set(_tokenize(" ".join(haystack_parts)))
        if not entry_tokens:
            continue

        overlap = query_tokens.intersection(entry_tokens)
        keyword_hits = query_tokens.intersection(set(_tokenize(" ".join(entry.get("keywords", [])))))
        score = len(overlap) + 1.5 * len(keyword_hits)

        if score >= 2.0:
            scored.append((score, entry))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in scored[:top_k]]


def answer_from_curated_sources(
    query: str,
    kb_entries: List[Dict[str, Any]],
    portal_filter: Optional[str] = None,
    language: str = "en",
    bedrock_client: Any = None,
) -> Dict[str, Any]:
    """Answer student's troubleshooting question strictly from curated official entries."""
    matches = retrieve_curated_entries(query, kb_entries, portal_filter=portal_filter)

    if not matches:
        return {
            "answered": False,
            "grounded_only": True,
            "message": (
                "I could not find a verified official resolution for this exact issue in the curated "
                "MahaDBT 2.0 / NSP knowledge base. To avoid giving incorrect advice, please check the "
                "official portal helpdesks below or contact your college scholarship nodal officer."
            ),
            "steps": [],
            "sources": OFFICIAL_HELPDESK_FALLBACK,
        }

    primary = matches[0]
    sources = [
        {
            "title": m.get("source_title", m.get("title")),
            "url": m.get("official_url"),
            "portal_id": m.get("portal_id"),
            "last_checked": m.get("last_checked"),
        }
        for m in matches
        if m.get("official_url")
    ]

    # Optional Bedrock synthesis strictly bounded to the curated matches
    synthesized_answer: Optional[str] = None
    if bedrock_client is not None:
        try:
            synthesized_answer = bedrock_client.synthesize_curated_answer(
                query=query,
                curated_entries=matches,
                language=language,
            )
        except Exception:
            synthesized_answer = None

    return {
        "answered": True,
        "grounded_only": True,
        "matched_topic": primary.get("title"),
        "message": synthesized_answer or primary.get("official_resolution"),
        "steps": primary.get("steps", []),
        "sources": sources,
        "related_topics": [m.get("title") for m in matches[1:]],
    }
