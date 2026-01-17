from pathlib import Path
from typing import Dict, Any

from engine.providers.assembly.base import AssemblyProvider
from engine.core.registry import registry

# Import existing assembly utilities (DO NOT rewrite them)
from engine.motion import (
    build_timeline,
    render_timeline,
)
from engine.captions.burn import burn_captions
from engine.audio.bgm import mix_bgm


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

        fps = kwargs.get("fps", 24)
        transitions = kwargs.get("transitions", "mixed")
        burn_subtitles = kwargs.get("burn_captions", False)
        bgm_enabled = kwargs.get("bgm", False)

        output_dir: Path = assets["output_dir"]
        output_dir.mkdir(parents=True, exist_ok=True)

        final_video = output_dir / "final.mp4"
        output_with_audio = output_dir / "output_with_audio.mp4"

        # 1. Build timeline (clips + transitions)
        timeline_steps = build_timeline(
            frames=assets["frames"],
            fps=fps,
            transitions=transitions,
        )

        # 2. Render timeline
        render_timeline(
            timeline_steps=timeline_steps,
            output_path=final_video,
            fps=fps,
        )

        # 3. Attach narration audio
        from engine.audio.voice import attach_audio

        attach_audio(
            video_path=final_video,
            audio_path=assets["audio"],
            output_path=output_with_audio,
        )

        # 4. Optional BGM
        if bgm_enabled and "bgm" in assets:
            mix_bgm(
                video_path=output_with_audio,
                bgm_path=assets["bgm"],
                output_path=output_with_audio,
            )

        # 5. Optional caption burn-in
        if burn_subtitles and "captions" in assets:
            burn_captions(
                video_path=output_with_audio,
                srt_path=assets["captions"],
                output_path=output_with_audio,
            )

        return {
            "output": {
                "video_path": output_with_audio,
            },
            "metadata": {
                "provider": self.name,
                "fps": fps,
                "transitions": transitions,
            },
            "cost": {
                "provider": self.name,
                "usd": 0.0,
            },
        }


# Register provider on import
registry.register("assembly", FFmpegAssemblyProvider())