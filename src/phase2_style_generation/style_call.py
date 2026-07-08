"""
Phase 2 — Step: Generate one styled caption per requested style.

Uses gpt-oss-120b, whose Harmony output format keeps reasoning and the
final answer in separate channels — unlike Kimi, which mixes them into
one content stream and can burn the entire token budget on reasoning.

Style calls run concurrently (one thread per style) since there's no
rule against parallel API calls, and it keeps total runtime well under
the 10-minute budget even with ~12 hidden clips.
"""

import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

from src.phase2_style_generation.prompts import STYLE_GUIDANCE, SYSTEM_PROMPT_TEMPLATE

STYLE_MODEL = "accounts/fireworks/models/gpt-oss-120b"
MAX_TOKENS = 1500
REQUEST_TIMEOUT_SECONDS = 60  # safety net so one hung call can't stall the batch


def generate_captions(scene_report: str, styles: list[str], task_id: str) -> dict:
    client = OpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=os.environ["FIREWORKS_BASE_URL"],
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    valid_styles = [s for s in styles if s in STYLE_GUIDANCE]
    skipped = [s for s in styles if s not in STYLE_GUIDANCE]
    for style in skipped:
        print(f"[style_call] Unknown style '{style}' for task {task_id}, skipping.")

    captions = {}

    # Run all style calls for this task in parallel instead of one-by-one.
    with ThreadPoolExecutor(max_workers=len(valid_styles) or 1) as executor:
        future_to_style = {
            executor.submit(_generate_one_caption, client, scene_report, style, task_id): style
            for style in valid_styles
        }
        for future in as_completed(future_to_style):
            style = future_to_style[future]
            try:
                captions[style] = future.result()
            except Exception as e:
                print(f"[style_call] Thread for '{style}' on task {task_id} raised: {e}")
                captions[style] = f"A video showing the scene described: {scene_report[:80]}..."

    return captions


def _generate_one_caption(client: OpenAI, scene_report: str, style: str, task_id: str) -> str:
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(style_guidance=STYLE_GUIDANCE[style])

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Scene report:\n{scene_report}"},
    ]

    last_error = None
    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model=STYLE_MODEL,
                messages=messages,
                max_tokens=MAX_TOKENS,
                temperature=0.7,
                response_format={"type": "json_object"},
                extra_body={"reasoning_effort": "low"},
            )
            raw_text = (response.choices[0].message.content or "").strip()
            data = json.loads(raw_text)
            caption = str(data.get("caption", "")).strip()

            if caption:
                return caption

            last_error = "Empty caption field in JSON response"

        except Exception as e:
            last_error = e

    print(f"[style_call] Failed for '{style}' on task {task_id} after 2 attempts: {last_error}")
    return f"A video showing the scene described: {scene_report[:80]}..."