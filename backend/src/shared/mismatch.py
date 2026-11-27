"""Deterministic cross-document consistency and certificate validity checker.

Detects mismatches before the student submits on MahaDBT 2.0 or NSP:
- Name normalisation (Devanagari transliteration, honorifics stripping, initials expansion,
  variant mapping like Mohd/Mohammad, token-order insensitivity via rapidfuzz).
- DOB normalisation across multiple Indian formats (DD/MM/YYYY, DD-MM-YY, 12 Jan 2003, etc.).
- Cross-document comparisons across confirmed documents and profile:
  - Applicant name
  - Father's and mother's names
  - Date of Birth
  - Gender
  - Bank account holder vs applicant & Aadhaar seeding
  - Income certificate financial-year validity
  - Caste certificate vs declared category
  - Domicile state vs profile domicile

Strict rule: The decision logic is completely deterministic in code and NEVER calls an LLM.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Set, Tuple

try:
    from rapidfuzz import fuzz
except ImportError:
    # Fallback to difflib if rapidfuzz is not present
    from difflib import SequenceMatcher

    class FuzzFallback:
        @staticmethod
        def token_sort_ratio(s1: str, s2: str) -> float:
            t1 = " ".join(sorted(s1.split()))
            t2 = " ".join(sorted(s2.split()))
            return SequenceMatcher(None, t1, t2).ratio() * 100.0

        @staticmethod
        def ratio(s1: str, s2: str) -> float:
            return SequenceMatcher(None, s1, s2).ratio() * 100.0

    fuzz = FuzzFallback()  # type: ignore


# =============================================================================
# 1. Devanagari to Latin Transliteration
# =============================================================================

_DEVANAGARI_CONSONANTS: Dict[str, str] = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क्ष": "ksh", "ज्ञ": "gy", "त्र": "tr",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "d", "ढ़": "dh", "फ़": "f",
}

_DEVANAGARI_VOWELS: Dict[str, str] = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
}

_DEVANAGARI_MATRAS: Dict[str, str] = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
}

_VIRAMA = "्"
_ANUSVARA = "ं"
_CANDRABINDU = "ँ"
_VISARGA = "ः"


def transliterate_devanagari(text: str) -> str:
    """Transliterate Devanagari script (Hindi/Marathi) to Latin ASCII."""
    if not any("\u0900" <= ch <= "\u097f" for ch in text):
        return text

    result: List[str] = []
    i = 0
    chars = list(text)
    n = len(chars)

    while i < n:
        ch = chars[i]
        if ch in _DEVANAGARI_VOWELS:
            result.append(_DEVANAGARI_VOWELS[ch])
            i += 1
        elif ch in _DEVANAGARI_CONSONANTS:
            base_cons = _DEVANAGARI_CONSONANTS[ch]
            next_ch = chars[i + 1] if i + 1 < n else None
            if next_ch == _VIRAMA:
                result.append(base_cons)
                i += 2
            elif next_ch in _DEVANAGARI_MATRAS:
                result.append(base_cons + _DEVANAGARI_MATRAS[next_ch])
                i += 2
            elif next_ch == _ANUSVARA or next_ch == _CANDRABINDU:
                result.append(base_cons + "am")
                i += 2
            else:
                # Inherent 'a' if not at the end of word or if in middle
                is_end_of_word = (
                    i + 1 == n
                    or chars[i + 1] in {" ", "\t", "\n", "-", ".", ",", "/"}
                )
                if is_end_of_word and len(chars) > 2:
                    result.append(base_cons)
                else:
                    result.append(base_cons + "a")
                i += 1
        elif ch in _DEVANAGARI_MATRAS:
            result.append(_DEVANAGARI_MATRAS[ch])
            i += 1
        elif ch in (_ANUSVARA, _CANDRABINDU):
            result.append("m")
            i += 1
        elif ch == _VISARGA:
            result.append("h")
            i += 1
        elif ch == _VIRAMA:
            i += 1
        else:
            result.append(ch)
            i += 1

    return "".join(result)


# =============================================================================
# 2. Name Normalisation & Variant Tables
# =============================================================================

HONORIFICS: Set[str] = {
    "shri", "shree", "sri", "smt", "shrimati", "kumari", "km", "mr", "mrs",
    "ms", "dr", "late", "master", "prof", "sh", "smti",
}

# Equivalence clusters for Indian name variants.
# Each cluster maps all variant spellings to a canonical representative.
_VARIANT_CLUSTERS: List[Set[str]] = [
    {"mohd", "mohammad", "mohammed", "muhammad", "muhammed", "md"},
    {"laxmi", "lakshmi"},
    {"chaudhary", "choudhary", "choudhury", "chowdhury"},
    {"prasad", "parsad"},
    {"yadav", "jadhav"},
    {"sarma", "sharma"},
    {"patil", "pateel"},
    {"dixit", "dikshit"},
    {"verma", "barma"},
    {"agarwal", "agrawal", "aggarwal"},
    {"gupta", "gupte"},
    {"singh", "sinh"},
    {"joshi", "jyoshi"},
    {"deshmukh", "deshmukhe"},
]

_CANONICAL_NAME_MAP: Dict[str, str] = {}
for cluster in _VARIANT_CLUSTERS:
    canonical = sorted(cluster, key=len, reverse=True)[0]
    for variant in cluster:
        _CANONICAL_NAME_MAP[variant] = canonical


def canonicalize_token(token: str) -> str:
    """Map spelling variant to canonical token (e.g. 'mohd' -> 'mohammad')."""
    return _CANONICAL_NAME_MAP.get(token, token)


def normalize_name(name: Optional[str]) -> str:
    """Normalize a name: transliterate Devanagari, lowercase, strip honorifics."""
    if not name:
        return ""
    # 1. Transliterate Devanagari if present
    translit = transliterate_devanagari(name)
    # 2. Normalize unicode (NFKD) and strip non-ASCII marks
    normalized = unicodedata.normalize("NFKD", translit)
    # 3. Clean punctuation into space, keeping letters
    cleaned = re.sub(r"[^a-zA-Z\s]", " ", normalized.lower())
    # 4. Tokenize and filter out honorifics
    tokens = [tok for tok in cleaned.split() if tok not in HONORIFICS]
    return " ".join(tokens)


def tokenize_name(name: Optional[str]) -> List[str]:
    """Return list of tokens for a name."""
    norm = normalize_name(name)
    return norm.split() if norm else []


# =============================================================================
# 3. Deterministic Name Comparison
# =============================================================================

class NameMatchResult:
    EXACT = "EXACT"
    VARIANT = "VARIANT"
    TOKEN_REORDER = "TOKEN_REORDER"
    INITIAL_MATCH = "INITIAL_MATCH"
    INITIAL_CONFLICT = "INITIAL_CONFLICT"
    MISMATCH = "MISMATCH"
    MISSING = "MISSING"


def compare_names(name_a: Optional[str], name_b: Optional[str]) -> Tuple[str, str, float]:
    """Deterministically compare two person names.

    Returns:
        (status, explanation, confidence_score)
        where status is one of NameMatchResult values.
    """
    tokens_a = tokenize_name(name_a)
    tokens_b = tokenize_name(name_b)

    if not tokens_a or not tokens_b:
        return (NameMatchResult.MISSING, "One or both names are missing.", 0.0)

    # 1. Exact token match
    if tokens_a == tokens_b:
        return (NameMatchResult.EXACT, "Names match exactly.", 1.0)

    # 2. Canonical tokens match (variants like Mohd vs Mohammad, Laxmi vs Lakshmi)
    canon_a = [canonicalize_token(t) for t in tokens_a]
    canon_b = [canonicalize_token(t) for t in tokens_b]

    if canon_a == canon_b:
        return (
            NameMatchResult.VARIANT,
            f"Names match as standard Indian spelling variants ('{name_a}' and '{name_b}').",
            0.98,
        )

    # 3. Token order insensitivity (e.g. 'Patil Rajesh Suresh' vs 'Rajesh Suresh Patil')
    if sorted(canon_a) == sorted(canon_b):
        return (
            NameMatchResult.TOKEN_REORDER,
            f"Names contain identical name parts in different order ('{name_a}' vs '{name_b}').",
            0.95,
        )

    # 4. Initials checking (e.g. 'R. Kumar' vs 'Rajesh Kumar')
    # A token is an initial if len(token) == 1.
    initial_check = _check_initials_compatibility(tokens_a, tokens_b)
    if initial_check[0] is not None:
        return initial_check

    # 5. Rapidfuzz token sort ratio check with FALSE POSITIVE PROTECTION
    # Crucial rule: Indian names with different first names or surnames (e.g.
    # Rajesh vs Rakesh, Pooja Sharma vs Pooja Verma, Amit vs Ajit) must NEVER
    # be considered a match, even if rapidfuzz gives 80%+.
    str_a = " ".join(canon_a)
    str_b = " ".join(canon_b)
    sort_ratio = fuzz.token_sort_ratio(str_a, str_b)

    # Check if first name or last name is distinctly different
    if _are_distinct_people(canon_a, canon_b):
        return (
            NameMatchResult.MISMATCH,
            f"Different names detected: '{name_a}' vs '{name_b}'.",
            sort_ratio / 100.0,
        )

    if sort_ratio >= 90:
        return (
            NameMatchResult.VARIANT,
            f"Names have minor transliteration variation: '{name_a}' vs '{name_b}'.",
            sort_ratio / 100.0,
        )

    return (
        NameMatchResult.MISMATCH,
        f"Name mismatch between '{name_a}' and '{name_b}'.",
        sort_ratio / 100.0,
    )


def _check_initials_compatibility(
    tokens_a: List[str], tokens_b: List[str]
) -> Tuple[Optional[str], str, float]:
    """Check if one name uses initials for parts of the other name."""
    # Ensure tokens_short is the one with fewer or equal length tokens
    # e.g. ['r', 'kumar'] vs ['rajesh', 'kumar']
    if len(tokens_a) == len(tokens_b):
        # Could be 1-to-1 matching where one or more are initials
        has_initial = False
        initial_mismatch = False
        for ta, tb in zip(tokens_a, tokens_b):
            cta = canonicalize_token(ta)
            ctb = canonicalize_token(tb)
            if cta == ctb:
                continue
            if len(ta) == 1 or len(tb) == 1:
                has_initial = True
                if ta[0] != tb[0]:
                    initial_mismatch = True
                    break
            else:
                # Both are full words and differ: not an initial match/conflict
                return (None, "", 0.0)

        if initial_mismatch:
            return (
                NameMatchResult.INITIAL_CONFLICT,
                f"Conflicting name initials or parts: '{' '.join(tokens_a)}' vs '{' '.join(tokens_b)}'.",
                0.2,
            )
        if has_initial:
            return (
                NameMatchResult.INITIAL_MATCH,
                f"Name contains initial expansion: '{' '.join(tokens_a)}' vs '{' '.join(tokens_b)}'.",
                0.85,
            )

    # Check subset with initials (e.g. ['a', 's', 'patil'] vs ['aarav', 'suresh', 'patil'])
    # Or middle name omitted: ['rajesh', 'patil'] vs ['rajesh', 'suresh', 'patil']
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    if set_a.issubset(set_b) or set_b.issubset(set_a):
        # Middle name omitted
        return (
            NameMatchResult.INITIAL_MATCH,
            f"Middle name or part omitted: '{' '.join(tokens_a)}' vs '{' '.join(tokens_b)}'.",
            0.82,
        )

    return (None, "", 0.0)


def _are_distinct_people(canon_a: List[str], canon_b: List[str]) -> bool:
    """False-positive protection: detect if two names belong to different people."""
    if len(canon_a) != len(canon_b):
        return True

    # If both have >= 2 tokens (e.g. First Last)
    for ta, tb in zip(canon_a, canon_b):
        if ta == tb:
            continue
        # If lengths are both >= 3 and words differ
        # Words like 'rajesh' and 'rakesh' or 'sunita' and 'anita' or 'sharma' and 'verma'
        # are distinct Indian names/surnames.
        if len(ta) >= 3 and len(tb) >= 3:
            # Check character edit distance
            diffs = sum(1 for c1, c2 in zip(ta, tb) if c1 != c2) + abs(len(ta) - len(tb))
            # Even 1 character diff in first or last name is a completely different person!
            if diffs >= 1:
                return True

    return False


# =============================================================================
# 4. DOB Normalisation & Comparison
# =============================================================================

_MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def parse_date_flexible(raw: Optional[str]) -> Optional[date]:
    """Parse common Indian document date formats into a date object.

    Handles:
    - DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
    - YYYY-MM-DD, YYYY/MM/DD
    - DD-MM-YY, DD/MM/YY
    - 12 Jan 2003, 12 January 2003, Jan 12 2003, 12th August 2004
    """
    if not raw:
        return None
    val = str(raw).strip()
    if not val:
        return None

    # Clean ordinals like 12th, 1st, 2nd, 3rd
    cleaned = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", r"\1", val, flags=re.IGNORECASE)

    # 1. Standard numeric formats
    for fmt in (
        "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",
        "%Y/%m/%d", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y"
    ):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass

    # 2. Textual month formats (e.g. 12 Jan 2003, 12-Jan-2003, Jan 12, 2003)
    # Regex for DD-Mon-YYYY or DD Mon YYYY
    m1 = re.search(r"(\d{1,2})[\s\-\/\.]([a-zA-Z]+)[\s\-\/\.](\d{2,4})", cleaned)
    if m1:
        d_str, mon_str, y_str = m1.groups()
        mon = _MONTH_MAP.get(mon_str.lower())
        if mon:
            try:
                y = int(y_str)
                if y < 100:
                    y += 2000 if y <= 40 else 1900
                return date(y, mon, int(d_str))
            except ValueError:
                pass

    # Regex for Mon DD, YYYY
    m2 = re.search(r"([a-zA-Z]+)[\s\-\/\.](\d{1,2}),?[\s\-\/\.](\d{2,4})", cleaned)
    if m2:
        mon_str, d_str, y_str = m2.groups()
        mon = _MONTH_MAP.get(mon_str.lower())
        if mon:
            try:
                y = int(y_str)
                if y < 100:
                    y += 2000 if y <= 40 else 1900
                return date(y, mon, int(d_str))
            except ValueError:
                pass

    return None


def normalize_dob(raw: Optional[str]) -> Optional[str]:
    """Return canonical YYYY-MM-DD string or None."""
    parsed = parse_date_flexible(raw)
    return parsed.isoformat() if parsed else None


# =============================================================================
# 5. Gender Normalisation
# =============================================================================

def normalize_gender(raw: Optional[str]) -> Optional[str]:
    """Normalize gender strings to MALE, FEMALE, or OTHER."""
    if not raw:
        return None
    val = str(raw).strip().lower()
    if val in {"m", "male", "purush", "boy", "m."}:
        return "MALE"
    if val in {"f", "female", "stri", "mahila", "girl", "f."}:
        return "FEMALE"
    if val in {"t", "transgender", "other", "o"}:
        return "OTHER"
    return None


# =============================================================================
# 6. Cross-Document Mismatch Checker Engine
# =============================================================================

# Predefined fix steps for issues
_FIX_STEPS: Dict[str, List[str]] = {
    "name_initial": [
        "Verify your full name on Aadhaar and Income/Caste Certificate.",
        "If your Class 10/12 marksheet uses initials only, request a name-correction endorsement from your educational board or keep an official Gazette/affidavit ready.",
    ],
    "name_mismatch": [
        "Scholarship portals (especially MahaDBT Aadhaar-based DBT and NSP OTR) reject applications when the student name does not match Aadhaar/Bank records.",
        "Update the mismatched document or upload a Gazette/Affidavit name-change proof if supported by the portal.",
    ],
    "dob_mismatch": [
        "Ensure Date of Birth matches exactly across Class 10 Marksheet and Aadhaar before registering OTR or MahaDBT.",
        "If your Aadhaar DOB is incorrect, visit a nearby Aadhaar Seva Kendra with your Class 10 Certificate to correct it.",
    ],
    "parent_name_mismatch": [
        "Ensure your father's and mother's names are spelled consistently across academic marksheets and your Income/Caste certificates.",
        "Check that initials and titles (Shri/Late) do not cause validation failures on portal forms.",
    ],
    "gender_mismatch": [
        "Update your profile or contact the certificate issuing authority to correct the recorded gender.",
    ],
    "bank_holder_mismatch": [
        "DBT scholarships require an individual savings bank account in the student's own name.",
        "Accounts in parents' names or joint accounts without primary student ownership will cause payment rejection.",
    ],
    "bank_not_seeded": [
        "Visit your bank branch with your Aadhaar card and submit the NPCI Aadhaar Seeding Consent Form.",
        "Verify active seeding status on the official UIDAI Bank Seeding portal before submitting your scholarship.",
    ],
    "income_expired": [
        "Renew your Income Certificate through your state e-District / MahaOnline / Tehsildar portal.",
        "State schemes require an Income Certificate valid for the current academic / financial year.",
    ],
    "caste_category_mismatch": [
        "Your uploaded Caste Certificate category must match the reservation category declared in your profile.",
        "Re-upload the correct certificate or update your category to avoid immediate rejection under reserved quota.",
    ],
    "domicile_mismatch": [
        "State scholarship schemes require a valid Domicile Certificate issued by the state government where you are applying.",
        "Verify that your certificate matches your permanent residence state declared in your profile.",
    ],
}


def check_mismatches(
    profile: Dict[str, Any],
    documents: List[Dict[str, Any]],
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Run deterministic cross-document consistency checks.

    Compares across all CONFIRMED documents and the profile:
    - applicant name
    - father's and mother's names
    - date of birth
    - gender
    - bank account holder vs applicant & Aadhaar seeding
    - income-certificate financial-year validity
    - caste-certificate vs declared category
    - domicile

    Returns dictionary matching OpenAPI MismatchResponse contract:
    {
        "readyToApply": bool,
        "blockerCount": int,
        "warningCount": int,
        "findings": [MismatchFinding, ...]
    }
    """
    today = reference_date or date.today()
    findings: List[Dict[str, Any]] = []

    # Filter to confirmed documents
    def _is_confirmed(doc: Dict[str, Any]) -> bool:
        if "confirmed" in doc:
            return bool(doc["confirmed"])
        if "status" in doc:
            return str(doc["status"]).lower() == "confirmed"
        return True

    confirmed_docs = [d for d in documents if _is_confirmed(d)]

    # -------------------------------------------------------------------------
    # 1. Applicant Name Checks
    # -------------------------------------------------------------------------
    name_sources: List[Tuple[str, str]] = []
    if profile.get("full_name"):
        name_sources.append(("profile", str(profile["full_name"])))

    for doc in confirmed_docs:
        fields = doc.get("fields") or doc.get("extractedFields") or {}
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        c_name = fields.get("full_name") or fields.get("student_name") or fields.get("name")
        if c_name:
            name_sources.append((doc_type, str(c_name)))

    # Pairwise check against anchor (profile name or first available document)
    if len(name_sources) >= 2:
        anchor_doc, anchor_name = name_sources[0]
        for other_doc, other_name in name_sources[1:]:
            status, expl, _ = compare_names(anchor_name, other_name)
            if status in (NameMatchResult.MISMATCH, NameMatchResult.INITIAL_CONFLICT):
                findings.append({
                    "id": f"name-mismatch-{anchor_doc}-{other_doc}",
                    "severity": "BLOCKER",
                    "field": "full_name",
                    "docA": anchor_doc,
                    "valueA": anchor_name,
                    "docB": other_doc,
                    "valueB": other_name,
                    "plainExplanation": f"Name mismatch between {anchor_doc} ('{anchor_name}') and {other_doc} ('{other_name}'). {expl}",
                    "fixSteps": _FIX_STEPS["name_mismatch"],
                })
            elif status == NameMatchResult.INITIAL_MATCH:
                findings.append({
                    "id": f"name-initial-{anchor_doc}-{other_doc}",
                    "severity": "WARNING",
                    "field": "full_name",
                    "docA": anchor_doc,
                    "valueA": anchor_name,
                    "docB": other_doc,
                    "valueB": other_name,
                    "plainExplanation": f"Name formatting difference between {anchor_doc} ('{anchor_name}') and {other_doc} ('{other_name}'): one document uses initials. Scholarship portals may require full expansion.",
                    "fixSteps": _FIX_STEPS["name_initial"],
                })
            elif status in (NameMatchResult.EXACT, NameMatchResult.VARIANT, NameMatchResult.TOKEN_REORDER):
                findings.append({
                    "id": f"name-ok-{anchor_doc}-{other_doc}",
                    "severity": "OK",
                    "field": "full_name",
                    "docA": anchor_doc,
                    "valueA": anchor_name,
                    "docB": other_doc,
                    "valueB": other_name,
                    "plainExplanation": f"Names are consistent: '{anchor_name}' ({anchor_doc}) matches '{other_name}' ({other_doc}).",
                    "fixSteps": [],
                })

    # -------------------------------------------------------------------------
    # 2. Date of Birth Checks
    # -------------------------------------------------------------------------
    dob_sources: List[Tuple[str, str, Optional[date]]] = []
    if profile.get("date_of_birth"):
        p_raw = str(profile["date_of_birth"])
        dob_sources.append(("profile", p_raw, parse_date_flexible(p_raw)))

    for doc in confirmed_docs:
        fields = doc.get("fields") or doc.get("extractedFields") or {}
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        d_raw = fields.get("date_of_birth") or fields.get("dob")
        if d_raw:
            dob_sources.append((doc_type, str(d_raw), parse_date_flexible(str(d_raw))))

    parsed_dobs = [(d_type, raw, dt) for d_type, raw, dt in dob_sources if dt is not None]
    if len(parsed_dobs) >= 2:
        base_doc, base_raw, base_dt = parsed_dobs[0]
        for other_doc, other_raw, other_dt in parsed_dobs[1:]:
            if base_dt != other_dt:
                findings.append({
                    "id": f"dob-mismatch-{base_doc}-{other_doc}",
                    "severity": "BLOCKER",
                    "field": "date_of_birth",
                    "docA": base_doc,
                    "valueA": base_raw,
                    "docB": other_doc,
                    "valueB": other_raw,
                    "plainExplanation": f"Date of Birth conflict: {base_doc} has '{base_raw}' ({base_dt.isoformat()}), but {other_doc} has '{other_raw}' ({other_dt.isoformat()}).",
                    "fixSteps": _FIX_STEPS["dob_mismatch"],
                })
            else:
                findings.append({
                    "id": f"dob-ok-{base_doc}-{other_doc}",
                    "severity": "OK",
                    "field": "date_of_birth",
                    "docA": base_doc,
                    "valueA": base_raw,
                    "docB": other_doc,
                    "valueB": other_raw,
                    "plainExplanation": f"Date of Birth matches ({base_dt.isoformat()}) across {base_doc} and {other_doc}.",
                    "fixSteps": [],
                })

    # -------------------------------------------------------------------------
    # 3. Father's Name Checks
    # -------------------------------------------------------------------------
    father_sources: List[Tuple[str, str]] = []
    if profile.get("father_name"):
        father_sources.append(("profile", str(profile["father_name"])))

    for doc in confirmed_docs:
        fields = doc.get("fields") or doc.get("extractedFields") or {}
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        f_raw = fields.get("father_name") or fields.get("care_of") or fields.get("parent_name")
        if f_raw:
            cleaned = re.sub(r"^(?:S/O|D/O|C/O|W/O|Son of|Daughter of)\s*[:\-]?\s*", "", str(f_raw), flags=re.IGNORECASE).strip()
            if cleaned:
                father_sources.append((doc_type, cleaned))

    if len(father_sources) >= 2:
        f_base_doc, f_base_name = father_sources[0]
        for f_other_doc, f_other_name in father_sources[1:]:
            status, expl, _ = compare_names(f_base_name, f_other_name)
            if status in (NameMatchResult.MISMATCH, NameMatchResult.INITIAL_CONFLICT):
                findings.append({
                    "id": f"father-name-mismatch-{f_base_doc}-{f_other_doc}",
                    "severity": "BLOCKER",
                    "field": "father_name",
                    "docA": f_base_doc,
                    "valueA": f_base_name,
                    "docB": f_other_doc,
                    "valueB": f_other_name,
                    "plainExplanation": f"Father's name mismatch between {f_base_doc} ('{f_base_name}') and {f_other_doc} ('{f_other_name}'). {expl}",
                    "fixSteps": _FIX_STEPS["parent_name_mismatch"],
                })
            elif status == NameMatchResult.INITIAL_MATCH:
                findings.append({
                    "id": f"father-name-initial-{f_base_doc}-{f_other_doc}",
                    "severity": "WARNING",
                    "field": "father_name",
                    "docA": f_base_doc,
                    "valueA": f_base_name,
                    "docB": f_other_doc,
                    "valueB": f_other_name,
                    "plainExplanation": f"Father's name contains initials between {f_base_doc} ('{f_base_name}') and {f_other_doc} ('{f_other_name}').",
                    "fixSteps": _FIX_STEPS["parent_name_mismatch"],
                })
            else:
                findings.append({
                    "id": f"father-name-ok-{f_base_doc}-{f_other_doc}",
                    "severity": "OK",
                    "field": "father_name",
                    "docA": f_base_doc,
                    "valueA": f_base_name,
                    "docB": f_other_doc,
                    "valueB": f_other_name,
                    "plainExplanation": f"Father's name matches across {f_base_doc} and {f_other_doc}.",
                    "fixSteps": [],
                })

    # -------------------------------------------------------------------------
    # 4. Mother's Name Checks
    # -------------------------------------------------------------------------
    mother_sources: List[Tuple[str, str]] = []
    if profile.get("mother_name"):
        mother_sources.append(("profile", str(profile["mother_name"])))

    for doc in confirmed_docs:
        fields = doc.get("fields") or doc.get("extractedFields") or {}
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        m_raw = fields.get("mother_name")
        if m_raw:
            mother_sources.append((doc_type, str(m_raw)))

    if len(mother_sources) >= 2:
        m_base_doc, m_base_name = mother_sources[0]
        for m_other_doc, m_other_name in mother_sources[1:]:
            status, expl, _ = compare_names(m_base_name, m_other_name)
            if status in (NameMatchResult.MISMATCH, NameMatchResult.INITIAL_CONFLICT):
                findings.append({
                    "id": f"mother-name-mismatch-{m_base_doc}-{m_other_doc}",
                    "severity": "BLOCKER",
                    "field": "mother_name",
                    "docA": m_base_doc,
                    "valueA": m_base_name,
                    "docB": m_other_doc,
                    "valueB": m_other_name,
                    "plainExplanation": f"Mother's name mismatch between {m_base_doc} ('{m_base_name}') and {m_other_doc} ('{m_other_name}'). {expl}",
                    "fixSteps": _FIX_STEPS["parent_name_mismatch"],
                })
            else:
                findings.append({
                    "id": f"mother-name-ok-{m_base_doc}-{m_other_doc}",
                    "severity": "OK",
                    "field": "mother_name",
                    "docA": m_base_doc,
                    "valueA": m_base_name,
                    "docB": m_other_doc,
                    "valueB": m_other_name,
                    "plainExplanation": f"Mother's name matches across {m_base_doc} and {m_other_doc}.",
                    "fixSteps": [],
                })

    # -------------------------------------------------------------------------
    # 5. Gender Checks
    # -------------------------------------------------------------------------
    gender_sources: List[Tuple[str, str, Optional[str]]] = []
    if profile.get("gender"):
        g_raw = str(profile["gender"])
        gender_sources.append(("profile", g_raw, normalize_gender(g_raw)))

    for doc in confirmed_docs:
        fields = doc.get("fields") or doc.get("extractedFields") or {}
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        if fields.get("gender"):
            g_raw = str(fields["gender"])
            gender_sources.append((doc_type, g_raw, normalize_gender(g_raw)))

    parsed_genders = [(d_type, raw, gn) for d_type, raw, gn in gender_sources if gn is not None]
    if len(parsed_genders) >= 2:
        g_base_doc, g_base_raw, g_base_norm = parsed_genders[0]
        for g_other_doc, g_other_raw, g_other_norm in parsed_genders[1:]:
            if g_base_norm != g_other_norm:
                findings.append({
                    "id": f"gender-mismatch-{g_base_doc}-{g_other_doc}",
                    "severity": "BLOCKER",
                    "field": "gender",
                    "docA": g_base_doc,
                    "valueA": g_base_raw,
                    "docB": g_other_doc,
                    "valueB": g_other_raw,
                    "plainExplanation": f"Gender mismatch between {g_base_doc} ('{g_base_raw}') and {g_other_doc} ('{g_other_raw}').",
                    "fixSteps": _FIX_STEPS["gender_mismatch"],
                })
            else:
                findings.append({
                    "id": f"gender-ok-{g_base_doc}-{g_other_doc}",
                    "severity": "OK",
                    "field": "gender",
                    "docA": g_base_doc,
                    "valueA": g_base_raw,
                    "docB": g_other_doc,
                    "valueB": g_other_raw,
                    "plainExplanation": f"Gender matches ('{g_base_norm}') across {g_base_doc} and {g_other_doc}.",
                    "fixSteps": [],
                })

    # -------------------------------------------------------------------------
    # 6. Bank Account Holder vs Applicant & Aadhaar Seeding
    # -------------------------------------------------------------------------
    applicant_name = profile.get("full_name") or (name_sources[0][1] if name_sources else None)
    for doc in confirmed_docs:
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        if doc_type in ("bank_passbook", "bank_statement"):
            fields = doc.get("fields") or doc.get("extractedFields") or {}
            holder_name = fields.get("account_holder_name") or fields.get("holder_name")
            if holder_name and applicant_name:
                status, expl, _ = compare_names(applicant_name, str(holder_name))
                if status in (NameMatchResult.MISMATCH, NameMatchResult.INITIAL_CONFLICT):
                    findings.append({
                        "id": f"bank-holder-mismatch-{doc_type}",
                        "severity": "BLOCKER",
                        "field": "bank_account_holder",
                        "docA": "profile",
                        "valueA": str(applicant_name),
                        "docB": doc_type,
                        "valueB": str(holder_name),
                        "plainExplanation": f"Bank account holder ('{holder_name}') does not match student applicant ('{applicant_name}'). {expl}",
                        "fixSteps": _FIX_STEPS["bank_holder_mismatch"],
                    })
                elif status == NameMatchResult.INITIAL_MATCH:
                    findings.append({
                        "id": f"bank-holder-initial-{doc_type}",
                        "severity": "WARNING",
                        "field": "bank_account_holder",
                        "docA": "profile",
                        "valueA": str(applicant_name),
                        "docB": doc_type,
                        "valueB": str(holder_name),
                        "plainExplanation": f"Bank account holder name uses initials ('{holder_name}') compared to profile ('{applicant_name}').",
                        "fixSteps": _FIX_STEPS["name_initial"],
                    })
                else:
                    findings.append({
                        "id": f"bank-holder-ok-{doc_type}",
                        "severity": "OK",
                        "field": "bank_account_holder",
                        "docA": "profile",
                        "valueA": str(applicant_name),
                        "docB": doc_type,
                        "valueB": str(holder_name),
                        "plainExplanation": f"Bank account is verified in applicant's name ('{holder_name}').",
                        "fixSteps": [],
                    })

            # Aadhaar seeding check
            if fields.get("aadhaar_seeded") is False:
                findings.append({
                    "id": f"bank-aadhaar-not-seeded-{doc_type}",
                    "severity": "WARNING",
                    "field": "bank_aadhaar_seeding",
                    "docA": doc_type,
                    "valueA": "aadhaar_seeded: false",
                    "docB": "NPCI DBT requirement",
                    "valueB": "aadhaar_seeded: true",
                    "plainExplanation": "Bank account is marked as not Aadhaar-seeded for DBT payments.",
                    "fixSteps": _FIX_STEPS["bank_not_seeded"],
                })

    # -------------------------------------------------------------------------
    # 7. Income Certificate Financial-Year Validity
    # -------------------------------------------------------------------------
    for doc in confirmed_docs:
        doc_type = doc.get("docType") or doc.get("doc_type") or "document"
        if doc_type in ("income_certificate", "income_cert"):
            fields = doc.get("fields") or doc.get("extractedFields") or {}
            valid_until_raw = fields.get("valid_until") or fields.get("expiry_date")
            issue_date_raw = fields.get("issue_date")

            if valid_until_raw:
                valid_until_dt = parse_date_flexible(str(valid_until_raw))
                if valid_until_dt:
                    if valid_until_dt < today:
                        findings.append({
                            "id": f"income-cert-expired-{doc_type}",
                            "severity": "BLOCKER",
                            "field": "income_validity",
                            "docA": doc_type,
                            "valueA": f"valid_until: {valid_until_dt.isoformat()}",
                            "docB": "current_date",
                            "valueB": today.isoformat(),
                            "plainExplanation": f"Income Certificate expired on {valid_until_dt.isoformat()}.",
                            "fixSteps": _FIX_STEPS["income_expired"],
                        })
                    elif (valid_until_dt - today).days <= 30:
                        findings.append({
                            "id": f"income-cert-expiring-soon-{doc_type}",
                            "severity": "WARNING",
                            "field": "income_validity",
                            "docA": doc_type,
                            "valueA": f"valid_until: {valid_until_dt.isoformat()}",
                            "docB": "current_date",
                            "valueB": today.isoformat(),
                            "plainExplanation": f"Income Certificate expires soon on {valid_until_dt.isoformat()} (within {(valid_until_dt - today).days} days).",
                            "fixSteps": _FIX_STEPS["income_expired"],
                        })
                    else:
                        findings.append({
                            "id": f"income-cert-valid-{doc_type}",
                            "severity": "OK",
                            "field": "income_validity",
                            "docA": doc_type,
                            "valueA": f"valid_until: {valid_until_dt.isoformat()}",
                            "docB": "current_date",
                            "valueB": today.isoformat(),
                            "plainExplanation": f"Income Certificate is valid until {valid_until_dt.isoformat()}.",
                            "fixSteps": [],
                        })
            elif issue_date_raw:
                issue_dt = parse_date_flexible(str(issue_date_raw))
                if issue_dt:
                    age_days = (today - issue_dt).days
                    if age_days > 365:
                        findings.append({
                            "id": f"income-cert-older-than-1-year-{doc_type}",
                            "severity": "BLOCKER",
                            "field": "income_validity",
                            "docA": doc_type,
                            "valueA": f"issued: {issue_dt.isoformat()}",
                            "docB": "maximum_validity",
                            "valueB": "1 year (current FY)",
                            "plainExplanation": f"Income Certificate was issued on {issue_dt.isoformat()} (>1 year ago) and has expired for the current financial year.",
                            "fixSteps": _FIX_STEPS["income_expired"],
                        })
                    else:
                        findings.append({
                            "id": f"income-cert-valid-issue-{doc_type}",
                            "severity": "OK",
                            "field": "income_validity",
                            "docA": doc_type,
                            "valueA": f"issued: {issue_dt.isoformat()}",
                            "docB": "current_date",
                            "valueB": today.isoformat(),
                            "plainExplanation": f"Income Certificate issued within current financial year ({issue_dt.isoformat()}).",
                            "fixSteps": [],
                        })

    # -------------------------------------------------------------------------
    # 8. Caste Certificate vs Declared Category
    # -------------------------------------------------------------------------
    profile_category = str(profile.get("category", "")).strip().upper()
    caste_docs = [
        d for d in confirmed_docs
        if (d.get("docType") or d.get("doc_type")) in ("caste_certificate", "caste_cert")
    ]

    is_reserved = profile_category in {"OBC", "SC", "ST", "VJNT", "NT", "EWS", "SBC"}

    if is_reserved:
        if not caste_docs:
            findings.append({
                "id": "caste-certificate-missing",
                "severity": "BLOCKER",
                "field": "caste_category",
                "docA": "profile",
                "valueA": f"category: {profile_category}",
                "docB": "caste_certificate",
                "valueB": "Missing",
                "plainExplanation": f"You declared category '{profile_category}' in your profile, but no confirmed Caste Certificate is uploaded.",
                "fixSteps": _FIX_STEPS["caste_category_mismatch"],
            })
        else:
            for c_doc in caste_docs:
                doc_type = c_doc.get("docType") or c_doc.get("doc_type") or "caste_certificate"
                fields = c_doc.get("fields") or c_doc.get("extractedFields") or {}
                doc_category = str(fields.get("category") or fields.get("caste") or "").strip().upper()
                if doc_category:
                    # Check match
                    if profile_category in doc_category or doc_category in profile_category:
                        findings.append({
                            "id": f"caste-category-ok-{doc_type}",
                            "severity": "OK",
                            "field": "caste_category",
                            "docA": "profile",
                            "valueA": profile_category,
                            "docB": doc_type,
                            "valueB": doc_category,
                            "plainExplanation": f"Caste category '{profile_category}' matches certificate '{doc_category}'.",
                            "fixSteps": [],
                        })
                    else:
                        findings.append({
                            "id": f"caste-category-mismatch-{doc_type}",
                            "severity": "BLOCKER",
                            "field": "caste_category",
                            "docA": "profile",
                            "valueA": profile_category,
                            "docB": doc_type,
                            "valueB": doc_category,
                            "plainExplanation": f"Declared category '{profile_category}' contradicts Caste Certificate category '{doc_category}'.",
                            "fixSteps": _FIX_STEPS["caste_category_mismatch"],
                        })

    # -------------------------------------------------------------------------
    # 9. Domicile State Checks
    # -------------------------------------------------------------------------
    profile_domicile = str(profile.get("domicile_state", "")).strip()
    domicile_docs = [
        d for d in confirmed_docs
        if (d.get("docType") or d.get("doc_type")) in ("domicile_certificate", "domicile_cert")
    ]
    if profile_domicile and domicile_docs:
        for d_doc in domicile_docs:
            doc_type = d_doc.get("docType") or d_doc.get("doc_type") or "domicile_certificate"
            fields = d_doc.get("fields") or d_doc.get("extractedFields") or {}
            doc_state = str(fields.get("state") or fields.get("issuing_state") or "").strip()
            if doc_state:
                if profile_domicile.lower() == doc_state.lower():
                    findings.append({
                        "id": f"domicile-ok-{doc_type}",
                        "severity": "OK",
                        "field": "domicile",
                        "docA": "profile",
                        "valueA": profile_domicile,
                        "docB": doc_type,
                        "valueB": doc_state,
                        "plainExplanation": f"Domicile state matches: '{profile_domicile}'.",
                        "fixSteps": [],
                    })
                else:
                    findings.append({
                        "id": f"domicile-mismatch-{doc_type}",
                        "severity": "BLOCKER",
                        "field": "domicile",
                        "docA": "profile",
                        "valueA": profile_domicile,
                        "docB": doc_type,
                        "valueB": doc_state,
                        "plainExplanation": f"Profile domicile state '{profile_domicile}' does not match certificate state '{doc_state}'.",
                        "fixSteps": _FIX_STEPS["domicile_mismatch"],
                    })

    blocker_count = sum(1 for f in findings if f["severity"] == "BLOCKER")
    warning_count = sum(1 for f in findings if f["severity"] == "WARNING")

    return {
        "readyToApply": blocker_count == 0,
        "blockerCount": blocker_count,
        "warningCount": warning_count,
        "findings": findings,
    }
