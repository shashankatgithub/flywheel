from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from flywheel.engine.providers.base import BaseProvider


class FFmpegAssemblyProvider(BaseProvider):
    name = "ffmpeg"

    def run(self, **kwargs) -> Dict[str, Any]:
        video_path = self.assemble(**kwargs)
        return {"output": {"video_path": str(video_path)}}

    def assemble(
        self,
        *,
        images: List[Path],
        voice_path: Path,
        output_path: Path,
        fps: int = 24,
        clip_duration: float = 3.0,
        transition_duration: float = 0.5,
        width: int = 1080,
        height: int = 1920,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if not images:
            raise ValueError("images is required")
        for p in images:
            if not p.exists():
                raise FileNotFoundError(p)
        if not voice_path.exists():
            raise FileNotFoundError(voice_path)

        if clip_duration <= 0:
            audio_duration = self._probe_duration_seconds(voice_path)
            n = len(images)
            if n <= 0:
                raise ValueError("images is required")
            # Total video length for an xfade chain is approximately:
            #   total = n*clip_duration - (n-1)*transition_duration
            # Solve for clip_duration to match audio duration.
            clip_duration = max(0.2, (audio_duration + (n - 1) * transition_duration) / n)

        temp_dir = output_path.parent / "_tmp_clips"
        temp_dir.mkdir(parents=True, exist_ok=True)

        clips: List[Path] = []
        for idx, img in enumerate(images, start=1):
            clip = temp_dir / f"clip_{idx:03d}.mp4"
            frames_per_clip = max(1, int(round(fps * clip_duration)))
            # Simple Ken Burns-ish zoompan for movement
            # Use a deterministic slow zoom to avoid static feel.
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    str(img),
                    "-vf",
                    (
                        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                        f"crop={width}:{height},"
                        f"zoompan=z='min(zoom+0.0015,1.12)':d={frames_per_clip}:s={width}x{height}:fps={fps},"
                        "format=yuv420p"
                    ),
                    "-r",
                    str(fps),
                    "-frames:v",
                    str(frames_per_clip),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(clip),
                ],
                check=True,
            )
            clips.append(clip)

        # Build a sequential xfade chain.
        cmd = ["ffmpeg", "-y"]
        for c in clips:
            cmd += ["-i", str(c)]
        cmd += ["-i", str(voice_path)]

        # Each clip has duration clip_duration.
        # xfade offset is cumulative duration minus transitions.
        filter_parts: List[str] = []
        for i in range(len(clips)):
            filter_parts.append(f"[{i}:v]setpts=PTS-STARTPTS,format=yuv420p[v{i}]")

        last = "[v0]"
        offset = clip_duration - transition_duration
        for i in range(1, len(clips)):
            out = f"[x{i}]"
            filter_parts.append(
                f"{last}[v{i}]xfade=transition=fade:duration={transition_duration}:offset={max(0.0, offset)}{out}"
            )
            last = out
            offset += clip_duration - transition_duration

        filter_complex = ";".join(filter_parts)

        # Map voice as audio; shorten to audio length.
        cmd += [
            "-filter_complex",
            filter_complex,
            "-map",
            last,
            "-map",
            f"{len(clips)}:a",
            "-shortest",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]

        subprocess.run(cmd, check=True)

        # Best-effort cleanup
        for f in temp_dir.glob("*.mp4"):
            f.unlink(missing_ok=True)
        temp_dir.rmdir()

        return output_path

    def _probe_duration_seconds(self, path: Path) -> float:
        """Return media duration in seconds using ffprobe."""

        try:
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
        except Exception as e:
            raise RuntimeError(f"ffprobe failed for {path}: {e}")
