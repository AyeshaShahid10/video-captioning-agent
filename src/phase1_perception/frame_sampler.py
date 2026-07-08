"""
Phase 1 — Step 2: Sample frames from the downloaded video.

Extracts a fixed number of evenly spaced frames across the clip's
duration, resizes them to keep the vision-model payload small, and
saves them as JPEGs.
"""

import os
import tempfile
import cv2

NUM_FRAMES_TO_SAMPLE = 8
MAX_FRAME_WIDTH = 512
TEMP_DIR = tempfile.gettempdir()


def sample_frames(video_path: str, task_id: str) -> list[str]:
    """
    Extracts evenly spaced frames from a video file.

    Args:
        video_path: Local path to the downloaded video file.
        task_id: The task's unique ID, used to name output frame files.

    Returns:
        A list of local file paths to the saved JPEG frames, in order.

    Raises:
        RuntimeError: If the video can't be opened or has no frames.
    """
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video file: {video_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames <= 0:
        cap.release()
        raise RuntimeError(f"Video has no readable frames: {video_path}")

    # Evenly space frame indices across the clip's full duration.
    num_to_sample = min(NUM_FRAMES_TO_SAMPLE, total_frames)
    frame_indices = [
        int(i * (total_frames - 1) / max(num_to_sample - 1, 1))
        for i in range(num_to_sample)
    ]

    saved_paths = []

    for i, frame_index in enumerate(frame_indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        success, frame = cap.read()

        if not success:
            continue  # skip unreadable frames rather than failing the whole task

        frame = _resize_frame(frame, MAX_FRAME_WIDTH)

        frame_path = os.path.join(TEMP_DIR, f"frame_{task_id}_{i}.jpg")
        cv2.imwrite(frame_path, frame)
        saved_paths.append(frame_path)

    cap.release()

    if not saved_paths:
        raise RuntimeError(f"Failed to extract any frames from: {video_path}")

    return saved_paths


def _resize_frame(frame, max_width: int):
    """Resizes a frame down to max_width, preserving aspect ratio."""
    height, width = frame.shape[:2]

    if width <= max_width:
        return frame

    scale = max_width / width
    new_size = (max_width, int(height * scale))
    return cv2.resize(frame, new_size, interpolation=cv2.INTER_AREA)