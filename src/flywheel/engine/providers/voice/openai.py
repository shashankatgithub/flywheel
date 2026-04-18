from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from openai import OpenAI

from flywheel.engine.providers.voice.base import VoiceProvider


class OpenAIVoiceProvider(VoiceProvider):
    name = "openai"

    def __init__(self, api_key: Optional[str] = None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=api_key)

    def run(self, **kwargs) -> Dict[str, Any]:
        path = self.synthesize(**kwargs)
        return {"output": {"audio_path": str(path)}}

    def synthesize(
        self,
        text: str,
        *,
        output_path: Path,
        voice: str = "ash",
        instructions: Optional[str] = None,
        model: str = "gpt-4o-mini-tts",
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        request_kwargs: Dict[str, Any] = {
            "model": model,
            "voice": voice,
            "input": text,
        }
        if instructions and instructions.strip():
            request_kwargs["instructions"] = instructions.strip()

        try:
            with self.client.audio.speech.with_streaming_response.create(**request_kwargs) as response:
                response.stream_to_file(output_path)
        except TypeError:
            request_kwargs.pop("instructions", None)
            with self.client.audio.speech.with_streaming_response.create(**request_kwargs) as response:
                response.stream_to_file(output_path)

        return output_path
