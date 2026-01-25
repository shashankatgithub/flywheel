from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

from engine.bootstrap import ensure_default_providers_loaded
from engine.core.registry import registry
from engine.captions.srt import generate_srt

PathLike = Union[str, Path]


@dataclass(frozen=True)
class EngineConfig:
    image_provider: str
    voice_provider: str
    bgm_provider: str
    assembly_provider: str

    @staticmethod
    def from_env() -> "EngineConfig":
        return EngineConfig(
            image_provider=os.getenv("FLYWHEEL_IMAGE_PROVIDER", "openai"),
            voice_provider=os.getenv("FLYWHEEL_VOICE_PROVIDER", "openai"),
            bgm_provider=os.getenv("FLYWHEEL_BGM_PROVIDER", "pixabay"),
            assembly_provider=os.getenv("FLYWHEEL_ASSEMBLY_PROVIDER", "ffmpeg"),
        )


class Engine:
    """Vendor-agnostic engine facade.

    Higher layers (CrewAI tools, UI) should call this class.
    Provider implementations are selected by name via the registry.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        ensure_default_providers_loaded()
        self.config = config or EngineConfig.from_env()

    def generate_images(
        self,
        prompts: Sequence[str],
        *,
        output_dir: PathLike,
        size: str = "1024x1792",
        quality: str = "standard",
        provider: Optional[str] = None,
    ) -> List[str]:
        image_provider_name = provider or self.config.image_provider
        p = registry.get("image", image_provider_name)

        out = p.run(
            prompts=list(prompts),
            size=size,
            quality=quality,
            output_dir=Path(output_dir),
        )

        image_paths = out.get("output", {}).get("image_paths", [])
        return [str(Path(x)) for x in image_paths]

    def generate_voice(
        self,
        text: str,
        *,
        output_path: PathLike,
        voice: str = "alloy",
        provider: Optional[str] = None,
    ) -> str:
        voice_provider_name = provider or self.config.voice_provider
        p = registry.get("voice", voice_provider_name)

        out = p.run(
            text=text,
            voice=voice,
            output_path=Path(output_path),
        )

        audio_path = out.get("output", {}).get("audio_path")
        if not audio_path:
            raise RuntimeError("Voice provider did not return output.audio_path")
        return str(Path(audio_path))

    def fetch_bgm(
        self,
        *,
        duration_seconds: float,
        mood: str = "cinematic",
        output_path: PathLike,
        provider: Optional[str] = None,
    ) -> str:
        bgm_provider_name = provider or self.config.bgm_provider
        p = registry.get("bgm", bgm_provider_name)

        out = p.run(
            duration_seconds=float(duration_seconds),
            mood=mood,
            output_path=Path(output_path),
        )

        bgm_path = out.get("output", {}).get("bgm_path")
        if not bgm_path:
            raise RuntimeError("BGM provider did not return output.bgm_path")
        return str(Path(bgm_path))

    def generate_captions_srt(
        self,
        *,
        script: str,
        audio_path: PathLike,
        output_path: PathLike,
        max_chars: int = 70,
    ) -> str:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        generate_srt(
            script=script,
            audio_path=Path(audio_path),
            output_path=output_path,
            max_chars=max_chars,
        )

        return str(output_path)

    def assemble_video(
        self,
        *,
        frames: Sequence[PathLike],
        voice_path: PathLike,
        output_dir: PathLike,
        bgm_path: Optional[PathLike] = None,
        captions_path: Optional[PathLike] = None,
        fps: int = 24,
        clip_duration: float = 3.0,
        transitions_style: str = "cinematic",
        burn_captions: bool = False,
        provider: Optional[str] = None,
        voice_volume: float = 1.0,
        bgm_volume: float = 0.25,
    ) -> str:
        assembly_provider_name = provider or self.config.assembly_provider
        p = registry.get("assembly", assembly_provider_name)

        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        assets: Dict[str, Any] = {
            "frames": [Path(f) for f in frames],
            "audio": Path(voice_path),
            "output_dir": out_dir,
        }
        if bgm_path is not None:
            assets["bgm"] = Path(bgm_path)
        if captions_path is not None:
            assets["captions"] = Path(captions_path)

        result = p.run(
            assets=assets,
            fps=int(fps),
            clip_duration=float(clip_duration),
            transitions_style=transitions_style,
            burn_captions=bool(burn_captions),
            voice_volume=float(voice_volume),
            bgm_volume=float(bgm_volume),
        )

        video_path = result.get("output", {}).get("video_path")
        if not video_path:
            raise RuntimeError("Assembly provider did not return output.video_path")
        return str(Path(video_path))


_engine_singleton: Optional[Engine] = None


def get_engine() -> Engine:
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = Engine()
    return _engine_singleton
