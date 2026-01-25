from pathlib import Path
from typing import Dict, Any, Optional
import subprocess

from engine.providers.assembly.base import AssemblyProvider
from engine.core.registry import registry

from engine.motion import apply_zoom
from engine.transitions.planner import plan_transitions
from engine.transitions.renderer import render_timeline


class FFmpegAssemblyProvider(AssemblyProvider):
    """
    Assembly provider using local FFmpeg.
    Wraps the existing timeline + rendering pipeline.
    """

    name = "ffmpeg"

    def simulate(self, assets: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """
        Local FFmpeg has no direct cost.
        Time estimate is approximate.
        """
        frames = len(assets.get("frames", []))
        fps = kwargs.get("fps", 24)

        estimated_seconds = frames / fps if frames else 0

        return {
            "estimated_seconds": round(estimated_seconds, 2),
            "estimated_cost_usd": 0.0,
        }

    def run(self, assets: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """
        Assemble final video using FFmpeg pipeline.
        """

        fps: int = int(kwargs.get("fps", 24))
        clip_duration: float = float(kwargs.get("clip_duration", 3))
        transitions_style: str = str(kwargs.get("transitions_style", kwargs.get("style", "cinematic")))
        burn_subtitles: bool = bool(kwargs.get("burn_captions", False))

        voice_volume: float = float(kwargs.get("voice_volume", 1.0))
        bgm_volume: float = float(kwargs.get("bgm_volume", 0.25))

        output_dir: Path = assets["output_dir"]
        output_dir.mkdir(parents=True, exist_ok=True)

        frames = assets.get("frames") or []
        if not frames:
            raise ValueError("assets['frames'] is required")

        audio_path: Path = assets["audio"]
        if not Path(audio_path).exists():
            raise FileNotFoundError(audio_path)

        bgm_path: Optional[Path] = assets.get("bgm")
        captions_path: Optional[Path] = assets.get("captions")

        clips_dir = output_dir / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)

        clips = []
        for idx, frame_path in enumerate(frames, start=1):
            frame_path = Path(frame_path)
            if not frame_path.exists():
                raise FileNotFoundError(frame_path)
            clip_path = clips_dir / f"clip_{idx:03d}.mp4"
            apply_zoom(frame_path, clip_path, fps=fps, duration=clip_duration)
            clips.append(clip_path)

        timeline_video = output_dir / "final.mp4"
        transitions = plan_transitions(
            num_clips=len(clips),
            style=transitions_style,
            dry_run=False,
        )
        render_timeline(
            clips=clips,
            transitions=transitions,
            output_path=timeline_video,
            fps=fps,
        )

        output_with_audio = output_dir / "output_with_audio.mp4"

        if bgm_path is not None:
            bgm_path = Path(bgm_path)
            if not bgm_path.exists():
                raise FileNotFoundError(bgm_path)

            # Mix voice + bgm, keep video stream
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(timeline_video),
                    "-i",
                    str(audio_path),
                    "-i",
                    str(bgm_path),
                    "-filter_complex",
                    (
                        f"[1:a]volume={voice_volume}[va];"
                        f"[2:a]volume={bgm_volume}[ba];"
                        f"[va][ba]amix=inputs=2:duration=shortest:dropout_transition=2[a]"
                    ),
                    "-map",
                    "0:v",
                    "-map",
                    "[a]",
                    "-shortest",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    str(output_with_audio),
                ],
                check=True,
            )
        else:
            # Attach voice only
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(timeline_video),
                    "-i",
                    str(audio_path),
                    "-shortest",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    str(output_with_audio),
                ],
                check=True,
            )

        final_out = output_with_audio

        if burn_subtitles and captions_path is not None:
            captions_path = Path(captions_path)
            if not captions_path.exists():
                raise FileNotFoundError(captions_path)

            final_with_captions = output_dir / "output_with_audio_captions.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(output_with_audio),
                    "-vf",
                    f"subtitles={captions_path}",
                    "-c:a",
                    "copy",
                    str(final_with_captions),
                ],
                check=True,
            )
            final_out = final_with_captions

        return {
            "output": {
                "video_path": final_out,
            },
            "metadata": {
                "provider": self.name,
                "fps": fps,
                "transitions_style": transitions_style,
                "burn_captions": burn_subtitles,
            },
            "cost": {
                "provider": self.name,
                "usd": 0.0,
            },
        }


# Register provider on import
registry.register("assembly", FFmpegAssemblyProvider())