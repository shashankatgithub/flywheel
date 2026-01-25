from pathlib import Path
from typing import Dict, Any, Optional

from engine.providers.voice.base import VoiceProvider
from engine.audio.voice import generate_voiceover
from engine.core.registry import registry


class OpenAIVoiceProvider(VoiceProvider):
    """
    Voice provider backed by existing OpenAI TTS logic.
    Thin wrapper around engine/audio/voice.py
    """

    name = "openai"
    voices = ["alloy", "verse", "aria"]

    def simulate(self, text: str, voice: str = "alloy", **kwargs) -> Dict[str, Any]:
        """
        Rough cost estimation based on audio duration.
        """
        # Heuristic: ~150 words per minute, ~0.4 sec per sentence
        words = len(text.split())
        estimated_seconds = max(5, words / 2.5)

        # Conservative OpenAI TTS estimate (can refine later)
        estimated_cost_usd = round(estimated_seconds * 0.0005, 4)

        return {
            "estimated_seconds": round(estimated_seconds, 2),
            "estimated_cost_usd": estimated_cost_usd,
        }

    def run(
        self,
        text: str,
        voice: str = "alloy",
        output_path: Optional[Path] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate narration audio using existing generate_voice().
        """
        if output_path is None:
            output_path = Path("engine/video/audio/voice.wav")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Delegate to existing implementation
        generate_voiceover(
            text=text,
            output_path=output_path,
            voice=voice,
        )

        return {
            "output": {
                "audio_path": output_path,
            },
            "metadata": {
                "provider": self.name,
                "voice": voice,
            },
            "cost": {
                "provider": self.name,
                # Real accounting added later
                "usd": None,
            },
        }


# Register provider on import
registry.register("voice", OpenAIVoiceProvider())