"""Shared utility functions for Clara AI pipeline."""

import hashlib
import json
import copy
import re
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

MEMO_REQUIRED_FIELDS = [
    "account_id", "company_name", "business_hours", "office_address",
    "services_supported", "emergency_definition", "emergency_routing_rules",
    "non_emergency_routing_rules", "call_transfer_rules", "integration_constraints",
    "after_hours_flow_summary", "office_hours_flow_summary",
    "questions_or_unknowns", "notes"
]


def generate_account_id(company_name: str) -> str:
    """Generate deterministic account ID from company name."""
    normalized = company_name.strip().lower()
    hash_hex = hashlib.sha256(normalized.encode()).hexdigest()[:12]
    return f"acct_{hash_hex}"


def parse_chat_txt(chat_path: Path) -> dict:
    """Parse Zoom chat.txt and extract structured contact data."""
    result = {"emails": [], "phones": [], "names": [], "raw_lines": []}
    if not chat_path.exists():
        return result

    text = chat_path.read_text(encoding="utf-8", errors="replace")
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        result["raw_lines"].append(line)

        # Extract content after "From <name> :"
        match = re.search(r'From\s+.+?\s*:\s*(.+)', line)
        content = match.group(1).strip() if match else line

        # Extract emails
        emails = re.findall(r'[\w.+-]+@[\w.-]+\.\w+', content)
        result["emails"].extend(emails)

        # Extract phone numbers
        phones = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', content)
        result["phones"].extend(phones)

        # If content looks like a name (no @, no digits, short)
        if (not emails and not phones and len(content) < 60
                and not re.search(r'[@\d]', content)
                and len(content.split()) <= 5):
            result["names"].append(content)

    return result


def validate_memo(memo: dict) -> tuple[bool, list[str]]:
    """Validate Account Memo JSON has all required fields.
    Returns (is_valid, list_of_missing_fields).
    """
    missing = [f for f in MEMO_REQUIRED_FIELDS if f not in memo]
    return len(missing) == 0, missing


def ensure_memo_complete(memo: dict) -> dict:
    """Ensure all required fields exist. Fill missing with null and add to questions_or_unknowns."""
    if "questions_or_unknowns" not in memo or memo["questions_or_unknowns"] is None:
        memo["questions_or_unknowns"] = []

    for field in MEMO_REQUIRED_FIELDS:
        if field not in memo or memo[field] is None:
            if field not in ("questions_or_unknowns", "notes", "account_id"):
                memo["questions_or_unknowns"].append(
                    f"Missing: {field} — not found in transcript"
                )
            if field not in memo:
                memo[field] = None

    return memo


def patch_memo(v1: dict, updates: dict) -> tuple[dict, list[dict]]:
    """Merge onboarding updates into v1 memo.

    Rules:
    - Onboarding value overrides demo value (if different and non-null)
    - Null onboarding fields don't regress v1
    - Never change account_id
    - Log all changes

    Returns: (merged_memo, changes_list)
    """
    merged = copy.deepcopy(v1)
    changes = []

    for key, new_val in updates.items():
        if key == "account_id":
            continue
        if new_val is None:
            continue

        old_val = v1.get(key)

        if old_val is None:
            merged[key] = new_val
            changes.append({
                "field": key,
                "action": "filled",
                "old": None,
                "new": new_val,
                "source": "onboarding"
            })
        elif old_val != new_val:
            merged[key] = new_val
            changes.append({
                "field": key,
                "action": "updated",
                "old": old_val,
                "new": new_val,
                "source": "onboarding"
            })

    # Remove resolved items from questions_or_unknowns
    if merged.get("questions_or_unknowns"):
        resolved_fields = {c["field"] for c in changes if c["action"] == "filled"}
        merged["questions_or_unknowns"] = [
            q for q in merged["questions_or_unknowns"]
            if not any(f"Missing: {f}" in q for f in resolved_fields)
        ]

    return merged, changes


def read_json(path: Path) -> dict:
    """Read and parse a JSON file."""
    with open(path, "r") as f:
        return json.load(f)


def write_json(path: Path, data: dict) -> None:
    """Write dict as formatted JSON file, creating directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info(f"Wrote {path}")
