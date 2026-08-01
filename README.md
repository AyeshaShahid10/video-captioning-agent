# 🎬 Video Captioning Agent

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![License](https://img.shields.io/badge/License-MIT-green)

An AI agent that watches a short video clip and writes captions for it in four
distinct voices — **formal**, **sarcastic**, **humorous_tech**, and
**humorous_non_tech** — while keeping every joke grounded in what's actually
happening on screen.

> Originally built for the **AMD Developer Hackathon: ACT II** (Track 2 —
> Video Captioning), where the deliverable was a Docker container that reads
> video URLs and returns structured caption JSON. This repo has since been
> cleaned up for general use.

---

## Why this exists

Most "funny caption generator" demos ask one model to be factual *and* funny
in the same breath, which is exactly when hallucination creeps in — the model
invents a detail because it makes a better joke. This agent avoids that by
splitting **seeing** from **writing**: one model looks at the video and
reports only facts, and a second model turns those facts into four different
styles, with no room to invent anything not already reported.

## How it works

The pipeline runs in three phases:

```
video URL
   │
   ▼
┌─────────────────────┐
│ Phase 1 — Perception │  download clip → sample ~8–16 frames → vision model
└─────────────────────┘  produces a strictly factual scene report (JSON)
   │
   ▼
┌──────────────────────────┐
│ Phase 2 — Style Generation │  4 parallel calls (1 per style), each grounded
└──────────────────────────┘  in the same scene report from Phase 1
   │
   ▼
┌────────────────────────┐
│ Phase 3 — Integration   │  validates schema → writes results.json
└────────────────────────┘
```

**Phase 1 — Perception** (`src/phase1_perception/`)
Downloads the clip with retries and exponential backoff, then samples 8–16
frames spaced evenly across the clip's duration (more frames for longer
clips). Frames are captured by timestamp rather than raw frame index, since
frame-index seeking breaks on variable-frame-rate video. The frames are sent
to a vision-capable model (Fireworks AI) with strict instructions to report
only what's visible — setting, subjects, actions, notable details, mood — no
jokes, no speculation.

**Phase 2 — Style Generation** (`src/phase2_style_generation/`)
Takes that factual report and fires four concurrent, independent calls to a
language model — one per style — each constrained to build its caption only
from the reported facts. Keeping the calls separate means a sarcastic joke
can't leak into the formal caption's tone, and vice versa.

**Phase 3 — Integration** (`src/phase3_integration/`)
Orchestrates Phases 1 → 2 for every task (tasks run concurrently too),
validates the final output against the required schema, and writes
`results.json`. If any step fails for a given clip, the agent degrades
gracefully to a safe fallback caption instead of crashing the whole batch.

## Features

- 🧠 **Two-stage grounding** — facts and style are generated in separate model
  calls so creative tone can't distort accuracy
- ⚡ **Concurrent by default** — both the 4 styles per clip and multiple clips
  in a batch run in parallel via `ThreadPoolExecutor`
- 🔁 **Resilient to flaky inputs** — retries with backoff on downloads and
  model calls, adaptive frame sampling, and safe fallback captions so one bad
  clip or timeout doesn't sink the whole run
- ✅ **Schema-validated output** — results are checked against the required
  JSON shape (and round-tripped through `json.loads`/`dumps`) before being
  written to disk
- 🐳 **Container-first** — ships with a Dockerfile and a GitHub Actions
  workflow that builds and publishes the image to GHCR on every push to `main`

## Project structure

```
video-captioning-agent/
├── main.py                          # Entry point: reads tasks, runs the pipeline, writes results
├── input/
│   └── tasks.json                   # Sample input: list of {task_id, video_url, styles}
├── src/
│   ├── phase1_perception/
│   │   ├── download.py              # Downloads a clip with retry/backoff
│   │   ├── frame_sampler.py         # Extracts evenly time-spaced frames (OpenCV)
│   │   └── vision_call.py           # Vision model call → structured factual scene report
│   ├── phase2_style_generation/
│   │   ├── prompts.py               # Per-style prompt guidance
│   │   └── style_call.py            # Parallel per-style caption generation
│   └── phase3_integration/
│       ├── orchestrator.py          # Wires Phase 1 → Phase 2 across all tasks
│       └── validator.py             # Validates the final results schema
├── .github/workflows/
│   └── docker-build.yml             # Builds & pushes the image to GHCR on push to main
├── Dockerfile
└── requirements.txt
```

## Tech stack

| Purpose            | Tool                                             |
| ------------------ | ------------------------------------------------- |
| Language            | Python 3.11                                       |
| Vision model        | `kimi-k2p6` via [Fireworks AI](https://fireworks.ai) |
| Style/text model    | `gpt-oss-120b` via Fireworks AI                   |
| Video/frame handling| OpenCV (`opencv-python-headless`)                 |
| Concurrency         | `concurrent.futures.ThreadPoolExecutor`           |
| Packaging           | Docker, GitHub Actions → GHCR                     |

## Requirements

- Python 3.11+
- A [Fireworks AI](https://fireworks.ai) API key with access to a
  vision-capable model and a text model
- Docker (only needed if you want to build/run the container)

## Local setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/AyeshaShahid10/video-captioning-agent.git
   cd video-captioning-agent
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # on Windows: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Set your API credentials**

   Create a `.env` file in the project root (this is for local development
   only — it's already git-ignored, so it's never committed):
   ```env
   FIREWORKS_API_KEY=your_key_here
   FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1
   ```

4. **Provide input clips**

   Edit `input/tasks.json` with the clips you want captioned:
   ```json
   [
     {
       "task_id": "v1",
       "video_url": "https://example.com/clip1.mp4",
       "styles": ["formal", "sarcastic", "humorous_tech", "humorous_non_tech"]
     }
   ]
   ```

5. **Run the pipeline**
   ```bash
   python main.py
   ```

6. **Check the output**
   ```bash
   cat output/results.json
   ```

## Running with Docker

### Build the image

```bash
docker build --tag video-captioning-agent:latest .
```

On Apple Silicon (or any non-amd64 machine), the image was built and judged
on `linux/amd64`, so cross-build explicitly if that matters for your use case:
```bash
docker buildx build --platform linux/amd64 --tag video-captioning-agent:latest --load .
```

### Run the container

```bash
docker run --rm \
  -v "$(pwd)/input:/input" \
  -v "$(pwd)/output:/output" \
  -e FIREWORKS_API_KEY=your_key_here \
  -e FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1 \
  video-captioning-agent:latest
```

The container reads tasks from `/input/tasks.json` and writes results to
`/output/results.json`, then exits with code `0` on success.

### Prebuilt image

Every push to `main` automatically builds and publishes the image via
GitHub Actions (`.github/workflows/docker-build.yml`). Pull it directly
instead of building locally:
```bash
docker pull ghcr.io/ayeshashahid10/video-captioning-agent:latest
```

## Example output

```json
[
  {
    "task_id": "v1",
    "captions": {
      "formal": "A cyclist rides along a paved urban path lined with trees on an overcast afternoon.",
      "sarcastic": "Truly groundbreaking footage of a person riding a bike, exactly like every other bike video ever made.",
      "humorous_tech": "The cyclist pedals along at a steady framerate, no dropped packets in sight.",
      "humorous_non_tech": "Just a person and their bike, out here living their best two-wheeled life."
    }
  }
]
```

## Design notes

- The hackathon harness doesn't inject an API key for this track — credentials
  are read from environment variables at runtime, supplied by whoever runs
  the container.
- All model calls use Fireworks AI's JSON mode
  (`response_format={"type": "json_object"}`) so responses are clean and
  parseable without extra prompt-wrangling.
- Tested against the three official example clips (urban traffic, a kitten in
  a garden, an office worker) plus additional clips to check it doesn't
  overfit to the examples.

## License

MIT — see the hackathon submission rules for any additional
compliance requirements tied to the original entry.
