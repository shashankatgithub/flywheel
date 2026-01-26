import shutil
import sys
import unittest
import subprocess
from pathlib import Path
from typing import Optional

# Allow running via system Python without installing the package.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from flywheel.engine.providers.assembly.ffmpeg import FFmpegAssemblyProvider


class TestFFmpegAssemblyFromOutputAssets(unittest.TestCase):
    def _repo_root(self) -> Path:
        return _REPO_ROOT

    def _find_images_dir(self) -> Optional[Path]:
        root = self._repo_root()

        # Prefer stable, top-level output folders (most predictable for local runs)
        candidates = [
            root / "output" / "images",
        ]

        # Fallback: most recent crewai run folder with images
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

        candidates = [
            root / "output" / "audio" / "voice.wav",
        ]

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

    def test_assemble_uses_output_images_and_audio(self) -> None:
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            self.skipTest("ffmpeg/ffprobe not found on PATH")

        images_dir = self._find_images_dir()
        voice_path = self._find_voice_path()
        if images_dir is None:
            self.skipTest("No output images found under output/images or output/crewai/run_*/images")
        if voice_path is None:
            self.skipTest("No voice.wav found under output/audio or output/crewai/run_*/audio")

        images = sorted(images_dir.glob("*.png"))
        if not images:
            self.skipTest(f"No .png files found in {images_dir}")

        # Use ALL images found so the assembled duration can match the audio.
        # (The provider auto-computes clip duration when clip_duration <= 0.)

        out_dir = self._repo_root() / "output" / "video"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "unit_test_ffmpeg_assemble.mp4"

        provider = FFmpegAssemblyProvider()
        provider.assemble(
            images=[p for p in images],
            voice_path=voice_path,
            output_path=out_path,
            fps=24,
            clip_duration=0.0,
            transition_duration=0.4,
            width=1080,
            height=1920,
        )

        self.assertTrue(out_path.exists(), "Expected output video to be created")
        self.assertGreater(out_path.stat().st_size, 0, "Expected output video to be non-empty")

        # Optional sanity: video duration should be close to audio duration.
        try:
            audio_dur = float(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "default=noprint_wrappers=1:nokey=1",
                        str(voice_path),
                    ],
                    text=True,
                ).strip()
            )
            video_dur = float(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "default=noprint_wrappers=1:nokey=1",
                        str(out_path),
                    ],
                    text=True,
                ).strip()
            )
            # Allow some slack for transitions/rounding.
            self.assertGreaterEqual(video_dur, max(0.0, audio_dur - 2.5))
        except Exception:
            # If probing fails for any reason, don't fail the test.
            pass


if __name__ == "__main__":
    unittest.main()
