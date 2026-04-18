from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from flywheel.engine.providers.base import BaseProvider


class VoiceProvider(BaseProvider, ABC):
    @abstractmethod
    def synthesize(
        self,
        text: str,
        *,
        output_path: Path,
        voice: str = "ash",
        instructions: Optional[str] = None,
        model: str = "gpt-4o-mini-tts",
    ) -> Path:
        raise NotImplementedError
