"""
Main entry point for the Track 2 Video Captioning container.

Reads tasks, runs the orchestrator for every task, validates the output,
and writes results before exiting. Uses /input and /output when running
in the Linux container; falls back to local ./input and ./output when
running directly on Windows/Mac for development.
"""

import json
import os
import sys

from dotenv import load_dotenv
load_dotenv()

from src.phase3_integration.orchestrator import process_all_tasks
from src.phase3_integration.validator import validate_results

def _resolve_paths():
    """Uses container-standard /input and /output if they exist or can be
    created; otherwise falls back to local ./input and ./output for dev."""
    container_input = "/input/tasks.json"
    container_output_dir = "/output"

    if os.path.isdir("/input") or os.name != "nt":
        # Running on Linux (container or WSL/Mac) — use standard paths.
        return container_input, os.path.join(container_output_dir, "results.json")

    # Running locally on Windows — use project-relative folders instead.
    return os.path.join("input", "tasks.json"), os.path.join("output", "results.json")


def main():
    input_path, output_path = _resolve_paths()

    if not os.path.exists(input_path):
        print(f"[main] Input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    print(f"[main] Loaded {len(tasks)} task(s) from {input_path}.")

    results = process_all_tasks(tasks)

    if not validate_results(results):
        print("[main] Results failed validation. Exiting with error.")
        sys.exit(1)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"[main] Wrote {len(results)} result(s) to {output_path}.")
    sys.exit(0)


if __name__ == "__main__":
    main()