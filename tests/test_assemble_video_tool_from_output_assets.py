import json
import shutil
import sys
import unittest
from pathlib import Path
from typing import Optional


# Allow running via system Python without installing the package.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))


class TestAssembleVideoToolFromOutputAssets(unittest.TestCase):
    def _repo_root(self) -> Path:
        return _REPO_ROOT

    def _find_images_dir(self) -> Optional[Path]:
        root = self._repo_root()
        candidates = [root / "output" / "images"]

        crewai_dir = root / "output" / "crewai"
        if crewai_dir.exists():
            run_dirs = sorted(
                [p for p in crewai_dir.glob("run_*") if p.is_dir()],
                reverse=True,
            )
            for run_dir in run_dirs:
                candidates.append(run_dir / "images")

        for d in candidates:
            if d.exists() and any(d.glob("*.png")):
                return d
        return None

    def _find_voice_path(self) -> Optional[Path]:
        root = self._repo_root()
        candidates = [root / "output" / "audio" / "voice.wav"]

        crewai_dir = root / "output" / "crewai"
        if crewai_dir.exists():
            run_dirs = sorted(
                [p for p in crewai_dir.glob("run_*") if p.is_dir()],
                reverse=True,
            )
            for run_dir in run_dirs:
                candidates.append(run_dir / "audio" / "voice.wav")

        for p in candidates:
            if p.exists() and p.stat().st_size > 0:
                return p
        return None

    def test_assemble_video_tool_uses_output_assets(self) -> None:
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            self.skipTest("ffmpeg/ffprobe not found on PATH")

        try:
            from flywheel.tools.production_tools import AssembleVideoTool
        except Exception as e:
            self.skipTest(f"Could not import AssembleVideoTool: {e}")

        images_dir = self._find_images_dir()
        voice_path = self._find_voice_path()
        if images_dir is None:
            self.skipTest("No output images found under output/images or output/crewai/run_*/images")
        if voice_path is None:
            self.skipTest("No voice.wav found under output/audio or output/crewai/run_*/audio")

        images = sorted(images_dir.glob("*.png"))
        if not images:
            self.skipTest(f"No .png files found in {images_dir}")

        out_dir = self._repo_root() / "output" / "video"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "unit_test_assemble_video_tool.mp4"

        # Provide per-cut transitions (N-1). If the caller emits unsupported names like "cut",
        # the provider normalizes that to a supported transition.
        transitions = "\n".join(["fade"] * (len(images) - 1))

        tool = AssembleVideoTool()
        result_json = tool._run(
            image_paths="\n".join(str(p) for p in images),
            voice_path=str(voice_path),
            transitions=transitions,
            output_path=str(out_path),
            fps=24,
            clip_duration=0.0,  # auto-fit to audio length
            transition_duration=0.4,
        )

        payload = json.loads(result_json)
        self.assertIn("video_path", payload)
        self.assertEqual(Path(payload["video_path"]), out_path)

        self.assertTrue(out_path.exists(), "Expected output video to be created")
        self.assertGreater(out_path.stat().st_size, 0, "Expected output video to be non-empty")


if __name__ == "__main__":
    unittest.main()
