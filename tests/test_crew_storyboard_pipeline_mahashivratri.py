from __future__ import annotations

import os
import re
import shutil
import time
import unittest
from pathlib import Path

from crewai import Crew, Process

from flywheel.crew import Flywheel


def _integration_enabled() -> bool:
    return os.getenv("FLYWHEEL_RUN_OPENAI_TESTS", "").lower() in {"1", "true", "yes"}


def _find_newest_file(root: Path, pattern: str, *, newer_than: float) -> Path | None:
    matches = list(root.rglob(pattern))
    if not matches:
        return None
    matches = [p for p in matches if p.is_file() and p.stat().st_mtime >= newer_than]
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


class TestCrewStoryboardPipelineMahashivratri(unittest.TestCase):
    def setUp(self) -> None:
        if not _integration_enabled():
            raise unittest.SkipTest("Set FLYWHEEL_RUN_OPENAI_TESTS=1 to run integration tests")

        if not os.getenv("OPENAI_API_KEY"):
            raise unittest.SkipTest("OPENAI_API_KEY not set")

        if shutil.which("ffmpeg") is None:
            raise unittest.SkipTest("ffmpeg not found on PATH")
        if shutil.which("ffprobe") is None:
            raise unittest.SkipTest("ffprobe not found on PATH")

    def test_crew_runs_storyboard_tasks_end_to_end(self) -> None:
        """Runs the CrewAI tasks: create_scenes_task -> generate_visuals_task -> generate_audio_task -> assemble_video_task.

        This test executes agents + LLM + tools, so it is opt-in only.

        Controls:
        - FLYWHEEL_OPENAI_E2E_MAX_SCENES (default: 3)
        """

        fixture_path = Path(__file__).parent / "fixtures" / "mahashivratri.md"
        if not fixture_path.exists():
            raise unittest.SkipTest(f"Missing fixture: {fixture_path}")

        max_scenes_env = os.getenv("FLYWHEEL_OPENAI_E2E_MAX_SCENES", "3").strip()
        try:
            max_scenes = max(1, int(max_scenes_env))
        except ValueError:
            raise unittest.SkipTest("Invalid FLYWHEEL_OPENAI_E2E_MAX_SCENES; must be an int")

        # Stable output locations for verification.
        out_root = Path("output") / "toolchain_manual"
        images_dir = out_root / "images_storyboard_openai"
        audio_path = out_root / "audio_storyboard_openai" / "voice.mp3"
        video_path = out_root / "video" / "final_storyboard_openai.mp4"

        images_dir.mkdir(parents=True, exist_ok=True)
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        video_path.parent.mkdir(parents=True, exist_ok=True)

        for p in images_dir.glob("scene*-*.png"):
            p.unlink(missing_ok=True)
        audio_path.unlink(missing_ok=True)
        video_path.unlink(missing_ok=True)

        # Build a minimal crew (only the 4 tasks you asked for).
        fw = Flywheel()
        agents = [
            fw.scene_director(),
            fw.visual_generator(),
            fw.audio_producer(),
            fw.video_assembler(),
        ]
        tasks = [
            fw.create_scenes_task(),
            fw.generate_visuals_task(),
            fw.generate_audio_task(),
            fw.assemble_video_task(),
        ]

        crew = Crew(
            agents=agents,
            tasks=tasks,
            process=Process.sequential,
            verbose=True,
        )

        start_ts = time.time()

        inputs = {
            # Agent prompt vars
            "topic": "Why is Mahashivratri celebrated?",
            "theme": "Hindu Mythology",
            "current_year": "2026",
            "language": "Hindi",
            # Storyboard vars
            "script_path": str(fixture_path),
            "shots_per_scene": 2,
            # Output routing vars
            "images_output_dir": str(images_dir),
            "audio_output_path": str(audio_path),
            "video_output_path": str(video_path),
            # Cost control hint for the LLM
            "max_scenes": max_scenes,
        }

        # Kickoff will run all tasks in order.
        crew.kickoff(inputs=inputs)

        # Primary expectation: video at the explicit path.
        if not video_path.exists():
            # Fallback: find newest mp4 in output/crewai if the LLM ignored output_path.
            newest = _find_newest_file(Path("output") / "crewai", "*.mp4", newer_than=start_ts)
            if newest is None:
                self.fail("No MP4 produced by crew run")
            video_path = newest

        self.assertTrue(video_path.exists(), f"Missing video: {video_path}")
        self.assertGreater(video_path.stat().st_size, 100_000, f"Video too small: {video_path}")

        # Verify audio exists.
        if not audio_path.exists():
            newest_audio = _find_newest_file(Path("output") / "crewai", "*.wav", newer_than=start_ts)
            if newest_audio is None:
                newest_audio = _find_newest_file(Path("output") / "crewai", "*.mp3", newer_than=start_ts)
            if newest_audio is None:
                self.fail("No audio produced by crew run")
            audio_path = newest_audio

        self.assertTrue(audio_path.exists(), f"Missing audio: {audio_path}")
        self.assertGreater(audio_path.stat().st_size, 10_000, f"Audio too small: {audio_path}")

        # Verify images exist and look like real generated images (not tiny solid-color placeholders).
        shots = sorted(images_dir.glob("scene*-*.png"))
        if not shots:
            # Fallback: locate images under output/crewai.
            newest_image = _find_newest_file(Path("output") / "crewai", "*.png", newer_than=start_ts)
            if newest_image is not None:
                shots = sorted({*newest_image.parent.glob("*.png")})

        self.assertTrue(shots, "No shot images produced")
        pattern = re.compile(r"scene\d{2}-[A-D]\.png$", re.IGNORECASE)
        for p in shots:
            self.assertTrue(pattern.search(p.name), f"Unexpected image name: {p.name}")
            self.assertGreater(p.stat().st_size, 20_000, f"Image too small (likely placeholder): {p}")


if __name__ == "__main__":
    unittest.main()
