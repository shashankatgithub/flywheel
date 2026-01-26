#!/usr/bin/env python
import sys
import warnings

from datetime import datetime
from pathlib import Path

from flywheel.crew import Flywheel

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

# This main file is intended to be a way for you to run your
# crew locally, so refrain from adding unnecessary logic into this file.
# Replace with inputs you want to test with, it will automatically
# interpolate any tasks and agents information

def run():
    """
    Run the crew.
    """

    # Output folders (always under ./output)
    out_root = Path("output")
    images_dir = out_root / "images"
    audio_dir = out_root / "audio"
    video_dir = out_root / "video"
    images_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    video_dir.mkdir(parents=True, exist_ok=True)

    audio_path = audio_dir / "voice.wav"
    video_path = video_dir / "final.mp4"

    # Optional: point the crew at a script markdown file.
    # For the Mahashivratri fixture, you can set this to:
    # Path("tests/fixtures/mahashivratri.md")
    script_path = None

    # Cost control hint for the LLM (your tasks may choose to honor this)
    max_scenes = 3

    inputs = {
        'topic': 'Consolidation in B2C AI market',
        'theme': 'AI and Future Technology',
        'current_year': str(datetime.now().year),
        'language': 'English',
        # Storyboard vars
        **({'script_path': str(script_path)} if script_path else {}),
        "shots_per_scene": 2,
        # Output routing vars
        "images_output_dir": str(images_dir),
        "audio_output_path": str(audio_path),
        "video_output_path": str(video_path),
        # Cost control hint for the LLM
        "max_scenes": max_scenes,
    }

    try:
        Flywheel().crew().kickoff(inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")


def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = {
        "topic": "AI LLMs",
        'current_year': str(datetime.now().year)
    }
    try:
        Flywheel().crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")

def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        Flywheel().crew().replay(task_id=sys.argv[1])

    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")

def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = {
        "topic": "AI LLMs",
        "current_year": str(datetime.now().year)
    }

    try:
        Flywheel().crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")

def run_with_trigger():
    """
    Run the crew with trigger payload.
    """
    import json

    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        raise Exception("Invalid JSON payload provided as argument")

    inputs = {
        "crewai_trigger_payload": trigger_payload,
        "topic": "",
        "current_year": ""
    }

    try:
        result = Flywheel().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}")
