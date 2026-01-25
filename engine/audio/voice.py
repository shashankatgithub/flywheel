from pathlib import Path
import os
from typing import Optional

from openai import OpenAI


def generate_voiceover(
    text: str,
    audio_dir: Optional[Path] = None,
    *,
    output_path: Optional[Path] = None,
    model: str = "gpt-4o-mini-tts",
    voice: str = "alloy",
) -> Path:
    """Generate narration audio using OpenAI TTS.

    Backwards-compatible with the old signature `generate_voiceover(text, audio_dir)`.
    Prefer `output_path` for callers that want an explicit filename.
    """

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    if output_path is None:
        if audio_dir is None:
            raise ValueError("Either audio_dir or output_path must be provided")
        output_path = audio_dir / "voice.wav"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    client = OpenAI(api_key=api_key)

    with client.audio.speech.with_streaming_response.create(
        model=model,
        voice=voice,
        input=text,
    ) as response:
        response.stream_to_file(output_path)

    return output_path