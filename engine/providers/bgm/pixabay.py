import os
import requests
from pathlib import Path
from typing import Dict, Any, Optional

from engine.providers.bgm.base import BGMProvider
from engine.core.registry import registry


class PixabayBGMProvider(BGMProvider):
    """
    Free background music provider using Pixabay API.
    License: Free for commercial use, no attribution required.
    """

    name = "pixabay"

    API_URL = "https://pixabay.com/api/music/"

    def _api_key(self) -> str:
        key = os.getenv("PIXABAY_API_KEY")
        if not key:
            raise RuntimeError("PIXABAY_API_KEY not set")
        return key

    def simulate(self, duration_seconds: float, **kwargs) -> Dict[str, Any]:
        return {
            "estimated_seconds": duration_seconds,
            "estimated_cost_usd": 0.0,
        }

    def run(
        self,
        duration_seconds: float,
        mood: str = "cinematic",
        output_path: Optional[Path] = None,
        **kwargs,
    ) -> Dict[str, Any]:

        if output_path is None:
            output_path = Path("engine/video/audio/bgm.mp3")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        params = {
            "key": self._api_key(),
            "q": mood,
            "per_page": 10,
        }

        resp = requests.get(self.API_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if not data.get("hits"):
            raise RuntimeError("No BGM tracks returned from Pixabay")

        track = data["hits"][0]
        audio_url = track["audio"]

        audio_data = requests.get(audio_url, timeout=30).content
        output_path.write_bytes(audio_data)

        return {
            "output": {
                "bgm_path": output_path,
            },
            "metadata": {
                "provider": self.name,
                "mood": mood,
                "source": "pixabay",
            },
            "cost": {
                "provider": self.name,
                "usd": 0.0,
            },
        }


# Register provider on import
registry.register("bgm", PixabayBGMProvider())
