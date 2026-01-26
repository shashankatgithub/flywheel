from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from flywheel.tools.production_tools import (
    AssembleVideoTool,
    GenerateNarrationAudioTool,
    GenerateSceneImagesTool,
)

from tests.utils_mahashivratri import load_fixture_text, parse_script


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY not set")
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg not found on PATH")

    parsed = parse_script(load_fixture_text())

    # Generate fewer scenes if you want to reduce cost.
    scene_prompts = parsed.scene_prompts
    narration_text = parsed.narration_text

    out_root = Path("output") / "toolchain_manual"
    images_dir = out_root / "images"
    audio_dir = out_root / "audio"
    video_dir = out_root / "video"

    images_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    video_dir.mkdir(parents=True, exist_ok=True)

    img_tool = GenerateSceneImagesTool()
    img_result = json.loads(
        img_tool._run(
            scene_prompts="\n".join(scene_prompts),
            style_guide=(
                "Consistent warm temple lighting, devotional cinematic look, "
                "same color palette, no text, no watermarks."
            ),
            output_dir=str(images_dir),
            size="1024x1792",
            quality="standard",
        )
    )
    print("Images:", img_result)

    tts_tool = GenerateNarrationAudioTool()
    tts_result = json.loads(
        tts_tool._run(
            narration_text=narration_text,
            output_path=str(audio_dir / "voice.wav"),
            voice="alloy",
        )
    )
    print("Audio:", tts_result)

    assemble_tool = AssembleVideoTool()
    assemble_result = json.loads(
        assemble_tool._run(
            image_paths="\n".join(img_result["image_paths"]),
            voice_path=tts_result["audio_path"],
            output_path=str(video_dir / "final.mp4"),
            fps=24,
            clip_duration=2.0,
            transition_duration=0.4,
        )
    )
    print("Video:", assemble_result)


if __name__ == "__main__":
    main()
