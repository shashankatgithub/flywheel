from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from PIL import Image

from flywheel.tools.production_tools import AssembleVideoTool
from flywheel.tools.storyboard_tools import CreateScenesTool


def _ffprobe_duration_seconds(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


class TestStoryboardFlowMahashivratri(unittest.TestCase):
    def setUp(self) -> None:
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            raise unittest.SkipTest("ffmpeg/ffprobe not found on PATH")

        self.fixture_path = (
            Path(__file__).resolve().parent / "fixtures" / "mahashivratri.md"
        )
        if not self.fixture_path.exists():
            raise unittest.SkipTest(f"Missing fixture: {self.fixture_path}")

        self.manual_audio = Path(
            "/Users/nirmitsrivastava/Documents/code/flywheel/output/toolchain_manual/audio/voice.wav"
        )
        if not self.manual_audio.exists():
            raise unittest.SkipTest(
                "Missing manual audio. Run the toolchain once to create output/toolchain_manual/audio/voice.wav"
            )

    def test_storyboard_to_named_shots_to_assembly(self) -> None:
        # 1) Create storyboard (create_scenes_task equivalent)
        create_tool = CreateScenesTool()
        storyboard_json = create_tool._run(
            script_path=str(self.fixture_path),
            shots_per_scene=2,
        )
        storyboard = json.loads(storyboard_json)
        shots = storyboard["shots"]
        self.assertTrue(shots, "Expected storyboard shots")
        self.assertTrue(all("shot_id" in s and "prompt" in s for s in shots))

        # 2) Generate visuals (offline): create placeholder images named scene01-A.png, ...
        out_root = Path("output") / "toolchain_manual"
        images_dir = out_root / "images_storyboard"
        video_dir = out_root / "video"
        images_dir.mkdir(parents=True, exist_ok=True)
        video_dir.mkdir(parents=True, exist_ok=True)

        image_paths = []
        for i, shot in enumerate(shots):
            shot_id = str(shot["shot_id"]).strip()
            path = images_dir / f"{shot_id}.png"

            # Create a deterministic solid-color image so the pipeline is testable without OpenAI.
            r = (37 * (i + 1)) % 255
            g = (91 * (i + 1)) % 255
            b = (53 * (i + 1)) % 255
            img = Image.new("RGB", (1080, 1920), (r, g, b))
            img.save(path, format="PNG")
            image_paths.append(path)

        # 3) Assemble using ALL images with auto duration based on audio length.
        out_path = video_dir / "final_storyboard_test.mp4"
        out_path.unlink(missing_ok=True)

        assemble_tool = AssembleVideoTool()
        assemble_result = assemble_tool._run(
            image_paths="\n".join([str(p) for p in image_paths]),
            voice_path=str(self.manual_audio),
            output_path=str(out_path),
            fps=24,
            clip_duration=0.0,  # auto
            transition_duration=0.3,
        )

        assembled = json.loads(assemble_result)
        video_path = Path(assembled["video_path"])
        self.assertTrue(video_path.exists(), f"Missing video: {video_path}")

        # Sanity: video duration should be close to audio duration (within 1s).
        audio_d = _ffprobe_duration_seconds(self.manual_audio)
        video_d = _ffprobe_duration_seconds(video_path)
        self.assertLess(abs(video_d - audio_d), 1.0, f"Duration mismatch audio={audio_d} video={video_d}")


if __name__ == "__main__":
    unittest.main()
