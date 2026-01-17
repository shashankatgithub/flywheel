from pathlib import Path
from openai import OpenAI
import os

assert os.getenv("OPENAI_API_KEY"), "OPENAI_API_KEY not set"

client = OpenAI()


def generate_voiceover(text: str, audio_dir: Path) -> Path:
    """
    Generate narration audio using OpenAI TTS.
    """
    audio_dir.mkdir(parents=True, exist_ok=True)
    output_path = audio_dir / "voice.wav"

    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=text,
    ) as response:
        response.stream_to_file(output_path)

    return output_path