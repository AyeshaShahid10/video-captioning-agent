# Video Captioning Agent

Built for the **AMD Developer Hackathon: ACT II** — Track 2 (Video Captioning).

An AI agent that watches a short video clip and generates captions in four distinct styles: `formal`, `sarcastic`, `humorous_tech`, and `humorous_non_tech`.

---

## How it works

The pipeline is split into three phases so that factual accuracy and creative tone never fight each other in the same model call:

**Phase 1 — Perception:** Downloads the clip, samples ~8 evenly spaced frames, and sends them to a vision-capable model on Fireworks AI to produce a purely factual scene description (no jokes, no style).

**Phase 2 — Style Generation:** Takes that factual scene report and makes four separate, focused calls to a language model on Fireworks AI — one per style — each grounded in the same facts so the humor/tone never drifts into inaccuracy.

**Phase 3 — Integration:** Orchestrates Phase 1 → Phase 2 for every task, validates the output against the required schema, and writes the final `results.json`.

---

## Project structure

---

## Requirements

- Python 3.11+
- A Fireworks AI API key with access to a vision-capable model and a text model
- Docker (for building/running the container)

---

## Local setup

1. Clone the repository:
```bash
   git clone https://github.com/YOUR_USERNAME/video-captioning-agent.git
   cd video-captioning-agent
```

2. Create a virtual environment and install dependencies:
```bash
   python -m venv .venv
   source .venv/bin/activate        # on Windows: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
```

3. Create a `.env` file in the project root (this is for **local development only** — never commit it):

4. Create an `input/tasks.json` file with your test clips:
```json
   [
     {
       "task_id": "v1",
       "video_url": "https://example.com/clip1.mp4",
       "styles": ["formal", "sarcastic", "humorous_tech", "humorous_non_tech"]
     }
   ]
```

5. Run the pipeline:
```bash
   python main.py
```

6. Check the output:
```bash
   cat output/results.json
```

---

## Running with Docker

### Build the image

The judging environment runs on `linux/amd64`. If you're building on Apple Silicon or any non-amd64 machine, include the platform flag explicitly:

```bash
docker buildx build --platform linux/amd64 --tag video-captioning-agent:latest --load .
```

On a standard Intel/AMD machine (or GitHub Actions), a normal build also works:

```bash
docker build --tag video-captioning-agent:latest .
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

The container reads tasks from `/input/tasks.json` and writes results to `/output/results.json`, then exits with code 0.

---

## Automated builds via GitHub Actions

This repository includes a GitHub Actions workflow (`.github/workflows/docker-build.yml`) that automatically builds and pushes the image to GitHub Container Registry on every push to `main` — no local Docker required. The resulting image is available at:

Pull it directly with:

```bash
docker pull ghcr.io/YOUR_USERNAME/video-captioning-agent:latest
```

---

## Output format

```json
[
  {
    "task_id": "v1",
    "captions": {
      "formal": "...",
      "sarcastic": "...",
      "humorous_tech": "...",
      "humorous_non_tech": "..."
    }
  }
]
```

---

## Notes

- No API key is injected by the hackathon harness for this track — the container reads credentials from environment variables at runtime, provided by whoever runs it.
- All model calls use Fireworks AI's JSON mode (`response_format={"type": "json_object"}`) to ensure clean, parseable output from the underlying reasoning models.
- Tested against the three official example clips (urban traffic, kitten in a garden, office worker) as well as additional clips to guard against overfitting to the examples.

---

## License

Submitted as part of the AMD Developer Hackathon: ACT II. See hackathon rules for submission and MIT-compliance requirements.