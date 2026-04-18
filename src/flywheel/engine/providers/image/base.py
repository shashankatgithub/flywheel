from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from flywheel.engine.providers.base import BaseProvider


@dataclass(frozen=True)
class ImageGenRequest:
    prompt: str
    filename: Optional[str] = None


class ImageProvider(BaseProvider, ABC):
    @abstractmethod
    def generate(
        self,
        requests: List[ImageGenRequest],
        *,
        output_dir: Path,
        size: str = "1024x1792",
        quality: str = "standard",
        style_guide: Optional[str] = None,
    ) -> List[Path]:
        """Generate images and return their file paths."""
        raise NotImplementedError
