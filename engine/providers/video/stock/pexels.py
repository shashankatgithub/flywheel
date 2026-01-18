import os
import requests
from pathlib import Path
from typing import Dict, Any, List, Optional

from engine.providers.base import BaseProvider
from engine.core.registry import registry


class PexelsStockVideoProvider(BaseProvider):
    """
    Free stock video provider using Pexels API.
    License: Free for commercial use, no attribution required.
    """

    name = "pexels"

    API_URL = "https://api.pexels.com/videos/search"

    def _api_key(self) -> str:
        key = os.getenv("PEXELS_API_KEY")
        if not key:
            raise RuntimeError("PEXELS_API_KEY not set")
        return key

    def simulate(self, queries: List[str], **kwargs) -> Dict[str, Any]:
        """
        Stock videos are free.
        We simulate availability + clip count only.
        """
        return {
            "queries": len(queries),
            "estimated_clips": min(len(queries), 5),
            "estimated_cost_usd": 0.0,
        }

    def run(
        self,
        queries: List[str],
        per_query: int = 1,
        output_dir: Optional[Path] = None,
        max_duration: int = 15,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Fetch stock videos from Pexels based on text queries.
        """

        if output_dir is None:
            output_dir = Path("engine/video/stock/pexels")

        output_dir.mkdir(parents=True, exist_ok=True)

        headers = {
            "Authorization": self._api_key(),
        }

        clips: List[Path] = []

        for q in queries:
            params = {
                "query": q,
                "per_page": per_query,
            }

            resp = requests.get(
                self.API_URL,
                headers=headers,
                params=params,
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

            for video in data.get("videos", [])[:per_query]:
                # Choose a medium resolution mp4
                files = video.get("video_files", [])
                if not files:
                    continue

                file = sorted(
                    files,
                    key=lambda f: abs(f.get("width", 0) - 720),
                )[0]

                url = file["link"]
                filename = f"pexels_{video['id']}.mp4"
                out_path = output_dir / filename

                video_data = requests.get(url, timeout=60).content
                out_path.write_bytes(video_data)

                clips.append(out_path)

        return {
            "output": {
                "clips": clips,
            },
            "metadata": {
                "provider": self.name,
                "source": "pexels",
            },
            "cost": {
                "provider": self.name,
                "usd": 0.0,
            },
        }


# Register provider on import
registry.register("stock_video", PexelsStockVideoProvider())
