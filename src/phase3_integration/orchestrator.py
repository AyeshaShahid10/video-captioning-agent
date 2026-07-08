"""
Phase 3 — Orchestrator: wires Phase 1 and Phase 2 together for every task,
and produces the final results list.
"""

from src.phase1_perception.download import download_clip
from src.phase1_perception.frame_sampler import sample_frames
from src.phase1_perception.vision_call import get_scene_report
from src.phase2_style_generation.style_call import generate_captions


def process_task(task: dict) -> dict:
    """
    Runs Phase 1 -> Phase 2 for a single task.

    Args:
        task: A dict with keys "task_id", "video_url", "styles".

    Returns:
        A dict: {"task_id": ..., "captions": {...}}
        Never raises — on failure, returns fallback captions for every
        requested style so one bad clip can't crash the whole run.
    """
    task_id = task["task_id"]
    video_url = task["video_url"]
    styles = task.get("styles", ["formal", "sarcastic", "humorous_tech", "humorous_non_tech"])

    try:
        video_path = download_clip(video_url, task_id)
        frames = sample_frames(video_path, task_id)
        scene_report = get_scene_report(frames, task_id)
        captions = generate_captions(scene_report, styles, task_id)

    except Exception as e:
        print(f"[orchestrator] Task {task_id} failed entirely: {e}")
        captions = {style: "A short video clip." for style in styles}

    # Guarantee every requested style has a caption, even if generate_captions
    # partially failed or returned a subset.
    for style in styles:
        if style not in captions or not captions[style]:
            captions[style] = "A short video clip."

    return {"task_id": task_id, "captions": captions}


def process_all_tasks(tasks: list[dict]) -> list[dict]:
    """Runs process_task for every task and collects the results."""
    results = []
    for task in tasks:
        print(f"[orchestrator] Processing task: {task.get('task_id')}")
        result = process_task(task)
        results.append(result)
    return results