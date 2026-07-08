"""
Phase 3 — Validator: confirms the results list is well-formed JSON
matching the required output schema before it gets written to disk.
"""

import json

REQUIRED_STYLES = {"formal", "sarcastic", "humorous_tech", "humorous_non_tech"}


def validate_results(results: list[dict]) -> bool:
    """
    Checks that results is a list of dicts, each with task_id and a
    captions dict containing non-empty string values.

    Returns:
        True if valid, False otherwise (logs the specific problem found).
    """
    if not isinstance(results, list):
        print("[validator] Results is not a list.")
        return False

    for entry in results:
        if "task_id" not in entry or "captions" not in entry:
            print(f"[validator] Entry missing task_id or captions: {entry}")
            return False

        captions = entry["captions"]
        if not isinstance(captions, dict):
            print(f"[validator] Captions is not a dict for task {entry.get('task_id')}")
            return False

        for style, caption in captions.items():
            if not isinstance(caption, str) or not caption.strip():
                print(f"[validator] Empty/invalid caption for style '{style}' in task {entry.get('task_id')}")
                return False

    # Round-trip check: catches any serialization issues before writing to disk.
    try:
        json.loads(json.dumps(results))
    except (TypeError, ValueError) as e:
        print(f"[validator] Results failed JSON round-trip: {e}")
        return False

    return True