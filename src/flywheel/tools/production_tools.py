from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from flywheel.engine.interface import get_engine


logger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)


class GenerateSceneImagesInput(BaseModel):
    scene_prompts: Optional[str] = Field(
        None, description="Newline-separated scene prompts (one image per line)."
    )
    shots_json: Optional[str] = Field(
        None,
        description=(
            "Optional JSON array of {shot_id, prompt}. If provided, images are saved as <shot_id>.png "
            "(e.g., scene01-A.png, scene01-B.png) and scene_prompts is ignored."
        ),
    )
    style_guide: Optional[str] = Field(
        None,
        description=(
            "Optional global style guide applied to every scene to keep coherence "
            "(character consistency, palette, camera style)."
        ),
    )
    output_dir: Optional[str] = Field(
        None,
        description="Where to write images. Defaults to output/crewai/run_*/images",
    )
    size: str = Field(
        "1024x1536",
        description=(
            "Image size. Recommended vertical is 1024x1536. "
            "Accepts legacy 1024x1792/1080x1920 and maps to 1024x1536."
        ),
    )
    quality: str = Field(
        "auto",
        description="Image quality (auto|low|medium|high). Accepts legacy values standard->auto, hd->high.",
    )


class GenerateSceneImagesTool(BaseTool):
    name: str = "Generate Scene Images"
    description: str = (
        "Generates coherent vertical images for each scene using the Engine interface (OpenAI provider). "
        "Returns JSON {output_dir, image_paths}."
    )
    args_schema: Type[BaseModel] = GenerateSceneImagesInput

    def _run(
        self,
        scene_prompts: Optional[str] = None,
        shots_json: Optional[str] = None,
        style_guide: Optional[str] = None,
        output_dir: Optional[str] = None,
        size: str = "1024x1536",
        quality: str = "auto",
    ) -> str:
        logger.info(
            "GenerateSceneImagesTool started (size=%s, quality=%s, output_dir=%s)",
            size,
            quality,
            output_dir,
        )
        prompts: List[str] = []
        named_shots: Optional[List[dict]] = None

        if shots_json and shots_json.strip():
            try:
                data = json.loads(shots_json)
            except Exception as e:
                raise ValueError(f"Invalid shots_json: {e}")
            if not isinstance(data, list) or not data:
                raise ValueError("shots_json must be a non-empty JSON array")
            named_shots = data
            logger.info("Generating %d named shot images", len(named_shots))
        else:
            if not scene_prompts or not scene_prompts.strip():
                raise ValueError("Provide either shots_json or scene_prompts")
            prompts = [l.strip() for l in scene_prompts.splitlines() if l.strip()]
            if not prompts:
                raise ValueError("No scene prompts provided")
            logger.info("Generating %d scene images", len(prompts))

        run_dir = Path(output_dir)
        run_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Images will be written to: %s", run_dir)

        engine = get_engine()
        if named_shots is not None:
            requests = []
            for item in named_shots:
                if not isinstance(item, dict):
                    raise ValueError("shots_json items must be objects")
                shot_id = str(item.get("shot_id", "")).strip()
                prompt = str(item.get("prompt", "")).strip()
                if not shot_id or not prompt:
                    raise ValueError("Each shots_json item must include non-empty shot_id and prompt")
                requests.append({"prompt": prompt, "filename": f"{shot_id}.png"})
                logger.info(
                    "Queued image %d/%d: %s",
                    len(requests),
                    len(named_shots),
                    f"{shot_id}.png",
                )

            from flywheel.engine.providers.image.base import ImageGenRequest

            image_paths = engine.generate_images(
                [ImageGenRequest(prompt=r["prompt"], filename=r["filename"]) for r in requests],
                output_dir=run_dir,
                size=size,
                quality=quality,
                style_guide=style_guide,
            )
        else:
            for i, p in enumerate(prompts, start=1):
                logger.info("Queued image %d/%d prompt: %s", i, len(prompts), (p[:120] + "...") if len(p) > 120 else p)
            image_paths = engine.generate_scene_images(
                prompts,
                output_dir=run_dir,
                size=size,
                quality=quality,
                style_guide=style_guide,
            )

        try:
            count = len(image_paths)  # type: ignore[arg-type]
        except Exception:
            count = None
        logger.info("Image generation completed%s", f" (count={count})" if count is not None else "")
        if isinstance(image_paths, list):
            for i, p in enumerate(image_paths, start=1):
                pp = Path(p)
                logger.info(
                    "Generated image %d/%d: %s%s",
                    i,
                    len(image_paths),
                    p,
                    " (exists)" if pp.exists() else " (missing)",
                )

        return json.dumps({"output_dir": str(run_dir), "image_paths": image_paths}, indent=2)


class GenerateNarrationAudioInput(BaseModel):
    narration_text: str = Field(..., description="Narration text (full script narration).")
    output_path: Optional[str] = Field(
        None,
        description="Path for the voiceover WAV. Defaults to output/crewai/run_*/audio/voice.wav",
    )
    instructions: Optional[str] = Field(
        None,
        description=(
            "Optional style/tone instructions for the TTS model (e.g., 'Speak in a cheerful and positive tone.')."
        ),
    )
    voice: str = Field("ash", description="OpenAI TTS voice.")


class GenerateNarrationAudioTool(BaseTool):
    name: str = "Generate Narration Audio"
    description: str = (
        "Synthesizes the full narration using the Engine interface (OpenAI TTS). "
        "Returns the audio path as JSON {audio_path}."
    )
    args_schema: Type[BaseModel] = GenerateNarrationAudioInput

    def _run(
        self,
        narration_text: str,
        output_path: Optional[str] = None,
        instructions: Optional[str] = None,
        voice: str = "ash",
    ) -> str:
        out_path = Path(output_path)

        logger.info(
            "GenerateNarrationAudioTool started (voice=%s, output_path=%s)",
            voice,
            out_path,
        )

        engine = get_engine()
        audio_path = engine.synthesize_voiceover(
            narration_text,
            output_path=out_path,
            voice=voice,
            instructions=instructions,
        )

        logger.info("Narration audio generated: %s", audio_path)

        return json.dumps({"audio_path": audio_path}, indent=2)


class AssembleVideoInput(BaseModel):
    image_paths: str = Field(..., description="Newline-separated image paths.")
    transitions: Optional[str] = Field(
        None,
        description=(
            "Newline-separated transitions aligned with image_paths order. "
            "Each transition applies between this image and the next."
        ),
    )
    voice_path: str = Field(..., description="Path to the narration audio file (wav).")
    output_path: Optional[str] = Field(
        None,
        description="Path for final MP4. Defaults to output/crewai/run_*/output/final.mp4",
    )
    fps: int = Field(24, description="Video FPS.")
    clip_duration: float = Field(3.0, description="Seconds per image clip.")
    transition_duration: float = Field(0.5, description="Crossfade duration between clips.")


class AssembleVideoTool(BaseTool):
    name: str = "Assemble Final Video"
    description: str = (
        "Stitches scene images + narration into a vertical MP4 with transitions using FFmpeg via the Engine interface. "
        "Returns JSON {video_path}."
    )
    args_schema: Type[BaseModel] = AssembleVideoInput

    def _run(
        self,
        image_paths: str,
        voice_path: str,
        transitions: Optional[str] = None,
        output_path: Optional[str] = None,
        fps: int = 24,
        clip_duration: float = 3.0,
        transition_duration: float = 0.5,
    ) -> str:
        frames: List[str] = [l.strip() for l in image_paths.splitlines() if l.strip()]
        if not frames:
            raise ValueError("No image paths provided")
        
        transition_list: Optional[List[str]] = None
        if transitions:
            transition_list = [t.strip() for t in transitions.splitlines() if t.strip()]

            if len(transition_list) not in {len(frames) - 1, len(frames)}:
                raise ValueError(
                    "Transitions must have length N-1 (per cut) or N (per frame)"
                )

        out_path = Path(output_path)

        logger.info(
            "AssembleVideoTool started (frames=%d, fps=%d, clip_duration=%.3fs, transition_duration=%.3fs, output_path=%s)",
            len(frames),
            int(fps),
            float(clip_duration),
            float(transition_duration),
            out_path,
        )
        logger.info("Voice path: %s", voice_path)
        for i, f in enumerate(frames, start=1):
            logger.info("Frame %d/%d: %s", i, len(frames), f)

        engine = get_engine()
        video_path = engine.assemble_video(
            image_paths=frames,
            voice_path=voice_path,
            output_path=out_path,
            fps=int(fps),
            clip_duration=float(clip_duration),
            transition_duration=float(transition_duration),
            transitions=transition_list,
        )

        logger.info("Video assembly completed: %s", video_path)

        return json.dumps({"video_path": video_path}, indent=2)
