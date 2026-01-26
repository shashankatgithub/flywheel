from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Union

from flywheel.engine.providers.assembly.ffmpeg import FFmpegAssemblyProvider
from flywheel.engine.providers.image.base import ImageGenRequest
from flywheel.engine.providers.image.openai import OpenAIImageProvider
from flywheel.engine.providers.voice.openai import OpenAIVoiceProvider

PathLike = Union[str, Path]


@dataclass(frozen=True)
class EngineConfig:
    image_provider: str = "openai"
    voice_provider: str = "openai"
    assembly_provider: str = "ffmpeg"


class Engine:
    """Engine facade used by CrewAI tools.

    This is the stable interface layer.
    Providers can later be swapped (SD/Replicate/etc.) behind this facade.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()

        # Provider instances (lazy where they require credentials)
        self._image_openai: Optional[OpenAIImageProvider] = None
        self._voice_openai: Optional[OpenAIVoiceProvider] = None
        self._assembly_ffmpeg = FFmpegAssemblyProvider()

    def _get_image_openai(self) -> OpenAIImageProvider:
        if self._image_openai is None:
            self._image_openai = OpenAIImageProvider()
        return self._image_openai

    def _get_voice_openai(self) -> OpenAIVoiceProvider:
        if self._voice_openai is None:
            self._voice_openai = OpenAIVoiceProvider()
        return self._voice_openai

    def generate_scene_images(
        self,
        scene_prompts: Sequence[str],
        *,
        output_dir: PathLike,
        size: str = "1024x1536",
        quality: str = "auto",
        style_guide: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> List[str]:
        provider = provider or self.config.image_provider
        if provider != "openai":
            raise ValueError(f"Unsupported image provider: {provider}")

        requests = [ImageGenRequest(prompt=p) for p in scene_prompts]
        paths = self._get_image_openai().generate(
            requests,
            output_dir=Path(output_dir),
            size=size,
            quality=quality,
            style_guide=style_guide,
        )
        return [str(p) for p in paths]

    def generate_images(
        self,
        requests: Sequence[ImageGenRequest],
        *,
        output_dir: PathLike,
        size: str = "1024x1536",
        quality: str = "auto",
        style_guide: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> List[str]:
        """Generate images from structured requests.

        This supports named outputs via ImageGenRequest.filename.
        """

        provider = provider or self.config.image_provider
        if provider != "openai":
            raise ValueError(f"Unsupported image provider: {provider}")

        paths = self._get_image_openai().generate(
            list(requests),
            output_dir=Path(output_dir),
            size=size,
            quality=quality,
            style_guide=style_guide,
        )
        return [str(p) for p in paths]

    def synthesize_voiceover(
        self,
        narration_text: str,
        *,
        output_path: PathLike,
        voice: str = "ash",
        instructions: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> str:
        provider = provider or self.config.voice_provider
        if provider != "openai":
            raise ValueError(f"Unsupported voice provider: {provider}")

        path = self._get_voice_openai().synthesize(
            narration_text,
            output_path=Path(output_path),
            voice=voice,
            instructions=instructions,
        )
        return str(path)

    def assemble_video(
        self,
        *,
        image_paths: Sequence[PathLike],
        voice_path: PathLike,
        output_path: PathLike,
        fps: int = 24,
        clip_duration: float = 3.0,
        transition_duration: float = 0.5,
        transitions: Optional[Sequence[str]] = None,
        provider: Optional[str] = None,
    ) -> str:
        provider = provider or self.config.assembly_provider
        if provider != "ffmpeg":
            raise ValueError(f"Unsupported assembly provider: {provider}")

        out = self._assembly_ffmpeg.assemble(
            images=[Path(p) for p in image_paths],
            voice_path=Path(voice_path),
            output_path=Path(output_path),
            fps=int(fps),
            clip_duration=float(clip_duration),
            transition_duration=float(transition_duration),
            transitions=list(transitions) if transitions is not None else None,
        )
        return str(out)


_engine_singleton: Optional[Engine] = None


def get_engine() -> Engine:
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = Engine()
    return _engine_singleton
