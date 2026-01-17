

from typing import Dict, Any
from engine.providers.base import BaseProvider


class BGMProvider(BaseProvider):
    """
    Base class for all Background Music providers.
    """

    category = "bgm"

    def simulate(self, duration_seconds: float, **kwargs) -> Dict[str, Any]:
        """
        Estimate cost and metadata for background music.
        """
        return {
            "estimated_seconds": duration_seconds,
            "estimated_cost_usd": 0.0,
        }

    def run(self, duration_seconds: float, **kwargs) -> Dict[str, Any]:
        """
        Generate or fetch background music.
        Must be implemented by subclasses.
        """
        raise NotImplementedError("BGMProvider.run() must be implemented by subclass")