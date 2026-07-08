"""
Phase 1 — Step 1: Download the video clip.

Downloads a video from a URL to a local temp file, with a timeout
and a single retry, so one bad network call can't hang the whole
container.
"""

"""
Phase 1 — Step 1: Download the video clip.

Downloads a video from a URL to a local temp file, with a timeout
and a single retry, so one bad network call can't hang the whole
container.
"""

import os
import time
import tempfile
import requests
DOWNLOAD_TIMEOUT_SECONDS = 300
MAX_RETRIES = 3
TEMP_DIR = tempfile.gettempdir()


def download_clip(video_url: str, task_id: str) -> str:
    """
    Downloads a video clip to a local temp file.

    Args:
        video_url: The URL of the video to download.
        task_id: The task's unique ID, used to name the local file.

    Returns:
        The local file path of the downloaded video.

    Raises:
        RuntimeError: If the download fails after retries.
    """
    local_path = os.path.join(TEMP_DIR, f"clip_{task_id}.mp4")

    last_error = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.get(video_url, timeout=DOWNLOAD_TIMEOUT_SECONDS, stream=True)
            response.raise_for_status()

            with open(local_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            return local_path

        except (requests.RequestException, OSError) as e:
            last_error = e
            if attempt < MAX_RETRIES:
                time.sleep(1)  # brief pause before retrying
                continue

    raise RuntimeError(
        f"Failed to download video for task {task_id} after {MAX_RETRIES + 1} attempts: {last_error}"
    )