from __future__ import annotations

import json
import os
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from flywheel.tools.production_tools import (
    AssembleVideoTool,
    GenerateNarrationAudioTool,
    GenerateSceneImagesTool,
)
from flywheel.tools.storyboard_tools import CreateScenesTool

from tests.utils_mahashivratri import load_fixture_text, parse_script


def _integration_enabled() -> bool:
    # Avoid accidental spend; opt-in explicitly.
    return os.getenv("FLYWHEEL_RUN_OPENAI_TESTS", "").lower() in {"1", "true", "yes"}


class TestProductionToolsMahashivratri(unittest.TestCase):
    def setUp(self) -> None:
        if not _integration_enabled():
            raise unittest.SkipTest("Set FLYWHEEL_RUN_OPENAI_TESTS=1 to run integration tests")

        if not os.getenv("OPENAI_API_KEY"):
            raise unittest.SkipTest("OPENAI_API_KEY not set")

        if shutil.which("ffmpeg") is None:
            raise unittest.SkipTest("ffmpeg not found on PATH")

    def test_generate_images_tts_and_assemble(self) -> None:
        script_md = load_fixture_text()
        parsed = parse_script(script_md)

        # Keep this cheap: 3 scenes only for test.
        scene_prompts = parsed.scene_prompts[:3]
        narration_text = parsed.narration_text

        with TemporaryDirectory() as td:
            root = Path(td)
            images_dir = root / "images"
            audio_dir = root / "audio"
            out_dir = root / "out"

            images_dir.mkdir(parents=True, exist_ok=True)
            audio_dir.mkdir(parents=True, exist_ok=True)
            out_dir.mkdir(parents=True, exist_ok=True)

            # 1) Images
            img_tool = GenerateSceneImagesTool()
            img_result = img_tool._run(
                scene_prompts="\n".join(scene_prompts),
                style_guide=(
                    "Consistent style across all scenes: warm temple lighting, cinematic depth of field, "
                    "realistic devotional mood, no text, no watermarks."
                ),
                output_dir=str(images_dir),
                size="1024x1792",
                quality="standard",
            )
            img_json = json.loads(img_result)
            image_paths = [Path(p) for p in img_json["image_paths"]]
            self.assertEqual(len(image_paths), len(scene_prompts))
            for p in image_paths:
                self.assertTrue(p.exists(), f"Missing image: {p}")

            # 2) TTS
            tts_tool = GenerateNarrationAudioTool()
            tts_result = tts_tool._run(
                narration_text=narration_text,
                output_path=str(audio_dir / "voice.wav"),
                voice="alloy",
            )
            tts_json = json.loads(tts_result)
            audio_path = Path(tts_json["audio_path"])
            self.assertTrue(audio_path.exists(), f"Missing audio: {audio_path}")

            # 3) Assemble
            assemble_tool = AssembleVideoTool()
            assemble_result = assemble_tool._run(
                image_paths="\n".join([str(p) for p in image_paths]),
                voice_path=str(audio_path),
                output_path=str(out_dir / "final.mp4"),
                fps=24,
                clip_duration=2.0,
                transition_duration=0.4,
            )
            assemble_json = json.loads(assemble_result)
            video_path = Path(assemble_json["video_path"])
            self.assertTrue(video_path.exists(), f"Missing video: {video_path}")
            self.assertEqual(video_path.suffix.lower(), ".mp4")


class TestStoryboardToolsMahashivratri(unittest.TestCase):
    def setUp(self) -> None:
        if not _integration_enabled():
            raise unittest.SkipTest("Set FLYWHEEL_RUN_OPENAI_TESTS=1 to run integration tests")

        if not os.getenv("OPENAI_API_KEY"):
            raise unittest.SkipTest("OPENAI_API_KEY not set")

        if shutil.which("ffmpeg") is None:
            raise unittest.SkipTest("ffmpeg not found on PATH")
        if shutil.which("ffprobe") is None:
            raise unittest.SkipTest("ffprobe not found on PATH")

    def test_storyboard_create_visuals_audio_assemble(self) -> None:
        """Runs the storyboard-based pipeline end-to-end using the real tools.

        Notes:
        - Opt-in only (FLYWHEEL_RUN_OPENAI_TESTS=1) to avoid accidental spend.
        - By default limits the number of scenes to keep this test affordable.
          Override with FLYWHEEL_OPENAI_E2E_MAX_SCENES (e.g. 9 for full script).
        """

        fixture_path = Path(__file__).parent / "fixtures" / "mahashivratri.md"
        if not fixture_path.exists():
            raise unittest.SkipTest(f"Missing fixture: {fixture_path}")

        max_scenes_env = os.getenv("FLYWHEEL_OPENAI_E2E_MAX_SCENES", "3").strip()
        try:
            max_scenes = max(1, int(max_scenes_env))
        except ValueError:
            raise unittest.SkipTest("Invalid FLYWHEEL_OPENAI_E2E_MAX_SCENES; must be an int")

        # 1) Create storyboard from markdown script
        create_tool = CreateScenesTool()
        storyboard_json = json.loads(
            create_tool._run(script_path=str(fixture_path), shots_per_scene=2)
        )

        scenes_all = storyboard_json.get("scenes") or []
        if not scenes_all:
            self.fail("CreateScenesTool returned no scenes")

        scenes = scenes_all[:max_scenes]
        shots = [shot for scene in scenes for shot in (scene.get("shots") or [])]
        if not shots:
            self.fail("Storyboard contains no shots")

        narration_text = " ".join(
            [str(scene.get("narration") or "").strip() for scene in scenes]
        ).strip()
        if not narration_text:
            self.fail("Storyboard contains no narration text")

        # 2) Generate visuals via shots_json (saves as <shot_id>.png)
        out_root = Path(
            "/Users/nirmitsrivastava/Documents/code/flywheel/output/toolchain_manual"
        )
        images_dir = out_root / "images_storyboard_openai"
        audio_dir = out_root / "audio_storyboard_openai"
        video_dir = out_root / "video"
        images_dir.mkdir(parents=True, exist_ok=True)
        audio_dir.mkdir(parents=True, exist_ok=True)
        video_dir.mkdir(parents=True, exist_ok=True)

        # Clean prior artifacts for a deterministic run
        for p in images_dir.glob("scene*-*.png"):
            p.unlink(missing_ok=True)
        voice_path = audio_dir / "voice.wav"
        voice_path.unlink(missing_ok=True)

        video_path = video_dir / "final_storyboard_openai.mp4"
        video_path.unlink(missing_ok=True)

        img_tool = GenerateSceneImagesTool()
        img_result = json.loads(
            img_tool._run(
                shots_json=json.dumps(shots),
                style_guide=(
                    "Consistent style across all shots: devotional Mahashivratri mood, cinematic lighting, "
                    "realistic humans, consistent characters/clothing across adjacent shots, no text, no watermarks."
                ),
                output_dir=str(images_dir),
                size="1024x1536",
                quality="auto",
            )
        )
        image_paths = [Path(p) for p in (img_result.get("image_paths") or [])]
        self.assertEqual(
            len(image_paths),
            len(shots),
            f"Expected {len(shots)} images for {len(shots)} shots",
        )
        for p in image_paths:
            self.assertTrue(p.exists(), f"Missing image: {p}")
            self.assertGreater(p.stat().st_size, 5_000, f"Image too small: {p}")

        # 3) Generate narration audio
        tts_tool = GenerateNarrationAudioTool()
        tts_result = json.loads(
            tts_tool._run(
                narration_text=narration_text,
                output_path=str(voice_path),
                voice="alloy",
            )
        )
        audio_path = Path(tts_result["audio_path"])
        self.assertTrue(audio_path.exists(), f"Missing audio: {audio_path}")
        self.assertGreater(audio_path.stat().st_size, 5_000, f"Audio too small: {audio_path}")

        # 4) Assemble final video (auto-timing based on audio length)
        assemble_tool = AssembleVideoTool()
        assemble_result = json.loads(
            assemble_tool._run(
                image_paths="\n".join([str(p) for p in image_paths]),
                voice_path=str(audio_path),
                output_path=str(video_path),
                fps=24,
                clip_duration=0.0,
                transition_duration=0.4,
            )
        )
        out_video_path = Path(assemble_result["video_path"])
        self.assertTrue(out_video_path.exists(), f"Missing video: {out_video_path}")
        self.assertEqual(out_video_path.suffix.lower(), ".mp4")
        self.assertGreater(out_video_path.stat().st_size, 50_000, f"Video too small: {out_video_path}")


class TestAssembleVideoToolManualAssets(unittest.TestCase):
    def setUp(self) -> None:
        if shutil.which("ffmpeg") is None:
            raise unittest.SkipTest("ffmpeg not found on PATH")

    def test_assemble_from_toolchain_manual_assets(self) -> None:
        images_dir = Path(
            "/Users/nirmitsrivastava/Documents/code/flywheel/output/toolchain_manual/images"
        )
        audio_path = Path(
            "/Users/nirmitsrivastava/Documents/code/flywheel/output/toolchain_manual/audio/voice.wav"
        )
        video_dir = Path(
            "/Users/nirmitsrivastava/Documents/code/flywheel/output/toolchain_manual/video"
        )

        if not images_dir.exists():
            raise unittest.SkipTest(f"Missing images dir: {images_dir}")
        if not audio_path.exists():
            raise unittest.SkipTest(f"Missing audio file: {audio_path}")

        image_paths = sorted(images_dir.glob("scene_*.png"))
        if not image_paths:
            raise unittest.SkipTest(f"No images found in: {images_dir}")

        video_dir.mkdir(parents=True, exist_ok=True)
        out_path = video_dir / "final_test.mp4"
        out_path.unlink(missing_ok=True)

        assemble_tool = AssembleVideoTool()
        assemble_result = assemble_tool._run(
            image_paths="\n".join([str(p) for p in image_paths]),
            voice_path=str(audio_path),
            output_path=str(out_path),
            fps=24,
            clip_duration=1.5,
            transition_duration=0.3,
        )

        assemble_json = json.loads(assemble_result)
        video_path = Path(assemble_json["video_path"])
        self.assertTrue(video_path.exists(), f"Missing video: {video_path}")
        self.assertEqual(video_path.suffix.lower(), ".mp4")


if __name__ == "__main__":
    unittest.main()
