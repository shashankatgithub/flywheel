from pathlib import Path
import soundfile as sf
from chatterbox.tts import generate


def synthesize(text: str, output_path: Path):
    """
    Generate human-like narration using Chatterbox.
    """
    audio, sample_rate = generate(
        text,
        voice="neutral",
        speed=1.0,
        emotion=None,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output_path, audio, sample_rate)

    return output_path