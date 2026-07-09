"""
Phase 3 — Orchestrator: wires Phase 1 and Phase 2 together for every task,
and produces the final results list.

Tasks run concurrently (not just the 4 style calls within a task) since
there's no rule against parallel API calls, and this is what keeps total
runtime safely under the 10-minute budget across ~12 hidden clips.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed

from src.phase1_perception.download import download_clip
from src.phase1_perception.frame_sampler import sample_frames
from src.phase1_perception.vision_call import get_scene_report
from src.phase2_style_generation.style_call import generate_captions

MAX_CONCURRENT_TASKS = 4  # lower this if you hit Fireworks rate-limit errors
DEFAULT_STYLES = ["formal", "sarcastic", "humorous_tech", "humorous_non_tech"]


def process_task(task: dict) -> dict:
    task_id = task["task_id"]
    video_url = task["video_url"]
    styles = task.get("styles", DEFAULT_STYLES)

    try:
        video_path = download_clip(video_url, task_id)
        frames = sample_frames(video_path, task_id)
        scene_report = get_scene_report(frames, task_id)
        captions = generate_captions(scene_report, styles, task_id)

    except Exception as e:
        print(f"[orchestrator] Task {task_id} failed entirely: {e}")
        captions = {style: "A short video clip." for style in styles}

    for style in styles:
        if style not in captions or not captions[style]:
            captions[style] = "A short video clip."

    return {"task_id": task_id, "captions": captions}


def process_all_tasks(tasks: list[dict]) -> list[dict]:
    """Runs process_task for every task concurrently, preserving order."""
    results = [None] * len(tasks)

    with ThreadPoolExecutor(max_workers=min(MAX_CONCURRENT_TASKS, len(tasks) or 1)) as executor:
        future_to_index = {executor.submit(process_task, task): i for i, task in enumerate(tasks)}
        for future in as_completed(future_to_index):
            index = future_to_index[future]
            task_id = tasks[index].get("task_id")
            try:
                results[index] = future.result()
                print(f"[orchestrator] Finished task: {task_id}")
            except Exception as e:
                print(f"[orchestrator] Unexpected error collecting task {task_id}: {e}")
                styles = tasks[index].get("styles", DEFAULT_STYLES)
                results[index] = {"task_id": task_id, "captions": {s: "A short video clip." for s in styles}}

    return results