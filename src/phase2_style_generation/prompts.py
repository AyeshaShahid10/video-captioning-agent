"""
Phase 2 — Style prompt templates.
"""

STYLE_GUIDANCE = {
    "formal": (
        "Write exactly one neutral, objective sentence describing the video. "
        "Professional tone, no jokes, no opinion, no exclamation marks."
    ),
    "sarcastic": (
        "Write exactly one sentence that is dry and ironic about the video. "
        "Do not invent details that aren't in the scene report."
    ),
    "humorous_tech": (
        "Write exactly one funny sentence that references technology, "
        "programming, or software culture, tied to what's actually shown."
    ),
    "humorous_non_tech": (
        "Write exactly one funny, everyday sentence anyone would find "
        "amusing. No jargon, no technical or inside references."
    ),
}

SYSTEM_PROMPT_TEMPLATE = """You are a caption writer. You will be given a factual
scene report describing a video clip. Write ONE caption in the requested style.

Rules:
- Stay factually consistent with the scene report. Do not invent new people,
  objects, or actions that aren't mentioned.
- Exactly one sentence, under 30 words.
- Respond in English.

Style instructions: {style_guidance}

Respond with ONLY a JSON object in exactly this format, with no other text:
{{"caption": "your one-sentence caption here"}}
"""