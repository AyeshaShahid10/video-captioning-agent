"""
Phase 1 — Step 3: Send sampled frames to a vision-capable model and get
back a structured, purely factual scene report.

Returns a structured dict instead of a single free-text paragraph — this
grounds Phase 2 in discrete fields (setting/subjects/actions/etc.), which
reduces the chance that style generation over-interprets or hallucinates
from a loosely-worded blob.
"""

import os
import json
import base64
import time
from openai import OpenAI

VISION_MODEL = "accounts/fireworks/models/kimi-k2p6"
MAX_TOKENS = 3000
REQUEST_TIMEOUT_SECONDS = 90

SCENE_SYSTEM_PROMPT = (
    "You are a professional video analyst. You will be shown frames sampled "
    "from a short video clip, in chronological order. Analyze them together as one clip.\n\n"
    "Respond with ONLY a JSON object in exactly this format, with no other text:\n"
    '{'
    '"setting": "where this takes place, in one short phrase",'
    '"subjects": "who or what is the main focus of the clip",'
    '"actions": "what happens, in temporal order if more than one thing occurs",'
    '"notable_details": "any visible on-screen text, unusual objects, or standout details, or empty string if none",'
    '"mood": "the overall visual tone or atmosphere, in a few words"'
    '}\n\n'
    "Be factual and specific — name actual objects, colors, and actions you can see. "
    "Do not speculate about anything not visibly present. Do not use humor or opinion."
)

REQUIRED_FIELDS = ["setting", "subjects", "actions", "notable_details", "mood"]


def get_scene_report(frames: list[dict], task_id: str) -> dict:
    client = OpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=os.environ["FIREWORKS_BASE_URL"],
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    content = [{"type": "text", "text": "Frames from the video clip, in chronological order:"}]
    for frame in frames:
        b64 = base64.b64encode(frame["jpeg_bytes"]).decode("utf-8")
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

    messages = [
        {"role": "system", "content": SCENE_SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]

    last_error = None
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=VISION_MODEL,
                messages=messages,
                max_tokens=MAX_TOKENS,
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            raw_text = (response.choices[0].message.content or "").strip()
            report = json.loads(raw_text)

            if _is_valid_report(report):
                return report

            last_error = f"Report missing required fields or too sparse: {report}"

        except Exception as e:
            last_error = e

        if attempt < 2:
            time.sleep(2 * (attempt + 1))  # 2s, then 4s

    print(f"[vision_call] Failed to get a valid scene report for task {task_id} after 3 attempts: {last_error}")
    return _fallback_report()


def _is_valid_report(report: dict) -> bool:
    if not isinstance(report, dict):
        return False
    if not all(field in report for field in REQUIRED_FIELDS):
        return False
    substantive_text = " ".join(str(report.get(f, "")) for f in ["setting", "subjects", "actions"])
    return len(substantive_text.strip()) >= 20


def _fallback_report() -> dict:
    return {
        "setting": "an outdoor or indoor scene",
        "subjects": "the main subject of the video",
        "actions": "activity taking place in the clip",
        "notable_details": "",
        "mood": "neutral",
    }


def format_scene_summary(report: dict) -> str:
    """Formats the structured report into a compact block for Phase 2 prompts."""
    lines = [
        f"Setting: {report.get('setting', '')}",
        f"Subjects: {report.get('subjects', '')}",
        f"Actions: {report.get('actions', '')}",
    ]
    if report.get("notable_details"):
        lines.append(f"Notable details: {report['notable_details']}")
    lines.append(f"Mood: {report.get('mood', '')}")
    return "\n".join(lines)