"""
Phase 1 — Step 1: Download a video clip to a local temp file.

Uses exponential backoff across 3 attempts instead of a single flat retry,
since a transient network blip on one of ~12 unseen hidden-clip URLs
shouldn't be allowed to fail the whole task.
"""

import os
import time
import tempfile
import requests

REQUEST_TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 3
MIN_VALID_SIZE_BYTES = 10_000  # guards against truncated/empty responses


def download_clip(video_url: str, task_id: str) -> str:
    last_error = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.get(video_url, stream=True, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()

            fd, path = tempfile.mkstemp(suffix=".mp4", prefix=f"{task_id}_")
            with os.fdopen(fd, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk)

            if os.path.getsize(path) < MIN_VALID_SIZE_BYTES:
                os.remove(path)
                raise RuntimeError("Downloaded file is suspiciously small — likely truncated or an error page")

            return path

        except Exception as e:
            last_error = e
            print(f"[download] Attempt {attempt + 1}/{MAX_ATTEMPTS} failed for task {task_id}: {e}")
            if attempt < MAX_ATTEMPTS - 1:
                time.sleep(2 ** attempt)  # 1s, then 2s

    raise RuntimeError(f"[download] All {MAX_ATTEMPTS} attempts failed for task {task_id}: {last_error}")