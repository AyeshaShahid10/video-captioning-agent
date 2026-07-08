"""
Phase 1 — Step 3: Send sampled frames to a vision model for scene analysis.
"""

import base64
import json
import os

from openai import OpenAI

VISION_MODEL = "accounts/fireworks/models/kimi-k2p6"  # only vision-capable models on this account
MAX_TOKENS = 3000

SCENE_SYSTEM_PROMPT = (
    "You are a professional video analyst. You will be shown frames sampled "
    "from a short video clip. Describe the setting, subjects, actions, and "
    "mood in plain, factual language.\n\n"
    "Respond with ONLY a JSON object in exactly this format, with no other text:\n"
    '{"scene_report": "a factual 2-4 sentence description of the video"}'
)


def _encode_image(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def get_scene_report(frame_paths: list[str], task_id: str) -> str:
    client = OpenAI(
        api_key=os.environ.get("FIREWORKS_API_KEY", ""),
        base_url=os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1"),
    )

    user_content: list[dict] = [
        {
            "type": "text",
            "text": f"These are {len(frame_paths)} frames sampled from a short video clip. Describe the scene.",
        }
    ]
    for path in frame_paths:
        user_content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{_encode_image(path)}"},
        })

    last_error = None
    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model=VISION_MODEL,
                messages=[
                    {"role": "system", "content": SCENE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                max_tokens=MAX_TOKENS,
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            raw_text = (response.choices[0].message.content or "").strip()
            data = json.loads(raw_text)
            report = str(data.get("scene_report", "")).strip()

            if report:
                return report

            last_error = "Empty scene_report field in JSON response"

        except Exception as e:
            last_error = e

    raise RuntimeError(f"Vision API call failed for task {task_id} after 2 attempts: {last_error}")