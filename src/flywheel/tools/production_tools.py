from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from engine.interface import get_engine
from engine.captions.srt import get_audio_duration


def _default_run_dir() -> Path:
    base = Path("runs") / "crewai"
    base.mkdir(parents=True, exist_ok=True)
    # Deterministic-ish per kickoff time; agents can pass output_dir explicitly to reuse.
    return base / datetime.now().strftime("run_%Y%m%d_%H%M%S")


class GenerateSceneImagesInput(BaseModel):
    scene_descriptions: str = Field(
        ..., description="Newline-separated visual scene descriptions (one per image)."
    )
    output_dir: Optional[str] = Field(
        None, description="Directory to write images. Defaults to a new runs/crewai/run_*/images folder."
    )
    size: str = Field("1024x1792", description="Image size, e.g. 1024x1792 for 9:16 vertical.")
    quality: str = Field("standard", description="OpenAI image quality (standard|hd).")


class GenerateSceneImagesTool(BaseTool):
    name: str = "Generate Scene Images"
    description: str = (
        "Generate vertical (9:16) images for each scene description using the Engine image provider. "
        "Returns JSON with image_paths and output_dir."
    )
    args_schema: Type[BaseModel] = GenerateSceneImagesInput

    def _run(self, scene_descriptions: str, output_dir: Optional[str] = None, size: str = "1024x1792", quality: str = "standard") -> str:
        engine = get_engine()

        prompts = [line.strip() for line in scene_descriptions.splitlines() if line.strip()]
        if not prompts:
            raise ValueError("No scene descriptions provided")

        run_dir = Path(output_dir) if output_dir else _default_run_dir() / "images"
        run_dir.mkdir(parents=True, exist_ok=True)

        image_paths = engine.generate_images(
            prompts,
            output_dir=run_dir,
            size=size,
            quality=quality,
        )

        return json.dumps({"output_dir": str(run_dir), "image_paths": image_paths}, indent=2)


class GenerateVoiceAndMusicInput(BaseModel):
    narration_text: str = Field(..., description="Narration text to synthesize.")
    output_dir: Optional[str] = Field(
        None, description="Directory to write audio assets. Defaults to a new runs/crewai/run_*/audio folder."
    )
    voice: str = Field("alloy", description="OpenAI TTS voice.")
    mood: str = Field("cinematic", description="BGM mood/search term (Pixabay).")


class GenerateVoiceAndMusicTool(BaseTool):
    name: str = "Generate Voice and Music"
    description: str = (
        "Generate voiceover (OpenAI) and background music (Pixabay) via the Engine. "
        "Returns JSON with voice_path, bgm_path, duration_seconds, output_dir."
    )
    args_schema: Type[BaseModel] = GenerateVoiceAndMusicInput

    def _run(self, narration_text: str, output_dir: Optional[str] = None, voice: str = "alloy", mood: str = "cinematic") -> str:
        engine = get_engine()

        run_dir = Path(output_dir) if output_dir else _default_run_dir() / "audio"
        run_dir.mkdir(parents=True, exist_ok=True)

        voice_path = run_dir / "voice.wav"
        bgm_path = run_dir / "bgm.mp3"

        voice_out = engine.generate_voice(
            narration_text,
            output_path=voice_path,
            voice=voice,
        )

        duration_seconds = get_audio_duration(Path(voice_out))

        bgm_out = engine.fetch_bgm(
            duration_seconds=duration_seconds,
            mood=mood,
            output_path=bgm_path,
        )

        return json.dumps(
            {
                "output_dir": str(run_dir),
                "voice_path": voice_out,
                "bgm_path": bgm_out,
                "duration_seconds": duration_seconds,
            },
            indent=2,
        )


class GenerateSRTInput(BaseModel):
    script_text: str = Field(..., description="The final narration/script text.")
    audio_path: str = Field(..., description="Path to the voiceover audio file.")
    output_path: Optional[str] = Field(
        None, description="Path to write the .srt. Defaults to runs/crewai/run_*/captions/captions.srt"
    )
    max_chars: int = Field(70, description="Max characters per caption line.")


class GenerateSRTTool(BaseTool):
    name: str = "Generate Captions (SRT)"
    description: str = "Generate an SRT captions file aligned to the audio duration. Returns the SRT path."
    args_schema: Type[BaseModel] = GenerateSRTInput

    def _run(self, script_text: str, audio_path: str, output_path: Optional[str] = None, max_chars: int = 70) -> str:
        engine = get_engine()

        if output_path is None:
            output_path = str(_default_run_dir() / "captions" / "captions.srt")

        srt_path = engine.generate_captions_srt(
            script=script_text,
            audio_path=audio_path,
            output_path=output_path,
            max_chars=int(max_chars),
        )

        return srt_path


class AssembleVideoInput(BaseModel):
    image_paths: str = Field(
        ..., description="Newline-separated image paths (one per scene)."
    )
    voice_path: str = Field(..., description="Path to voiceover audio (wav recommended).")
    bgm_path: Optional[str] = Field(None, description="Optional path to background music (mp3).")
    srt_path: Optional[str] = Field(None, description="Optional path to captions (.srt).")
    output_dir: Optional[str] = Field(
        None, description="Directory to write outputs. Defaults to runs/crewai/run_*/output folder."
    )
    fps: int = Field(24, description="Frames per second.")
    clip_duration: float = Field(3.0, description="Seconds per image clip before transitions.")
    transitions_style: str = Field("cinematic", description="Transition style (cinematic|nostalgic|default).")
    burn_captions: bool = Field(False, description="If true, burn subtitles into the MP4.")


class AssembleVideoTool(BaseTool):
    name: str = "Assemble Final Video"
    description: str = (
        "Assemble images + voice + optional BGM + optional SRT into a final MP4 using the Engine assembly provider. "
        "Returns JSON with video_path and output_dir."
    )
    args_schema: Type[BaseModel] = AssembleVideoInput

    def _run(
        self,
        image_paths: str,
        voice_path: str,
        bgm_path: Optional[str] = None,
        srt_path: Optional[str] = None,
        output_dir: Optional[str] = None,
        fps: int = 24,
        clip_duration: float = 3.0,
        transitions_style: str = "cinematic",
        burn_captions: bool = False,
    ) -> str:
        engine = get_engine()

        frames: List[str] = [line.strip() for line in image_paths.splitlines() if line.strip()]
        if not frames:
            raise ValueError("No image paths provided")

        out_dir = Path(output_dir) if output_dir else _default_run_dir() / "output"
        out_dir.mkdir(parents=True, exist_ok=True)

        video_path = engine.assemble_video(
            frames=frames,
            voice_path=voice_path,
            bgm_path=bgm_path,
            captions_path=srt_path,
            output_dir=out_dir,
            fps=int(fps),
            clip_duration=float(clip_duration),
            transitions_style=transitions_style,
            burn_captions=bool(burn_captions),
        )

        return json.dumps({"output_dir": str(out_dir), "video_path": video_path}, indent=2)
