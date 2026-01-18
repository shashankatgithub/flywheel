from pathlib import Path
from typing import Dict, Any, List, Optional
import os
from base64 import b64decode

from engine.providers.image.base import ImageProvider
from engine.core.registry import registry

# OpenAI client (new SDK style)
from openai import OpenAI


class OpenAIImageProvider(ImageProvider):
    """
    Image provider backed by OpenAI Images API (DALL·E / GPT-Image).
    """

    name = "openai"
    local = False

    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def simulate(self, prompts: List[str], **kwargs) -> Dict[str, Any]:
        """
        Cost simulation for OpenAI image generation.
        """
        images = len(prompts)

        # Conservative estimate ($0.04 per image)
        estimated_cost = round(images * 0.04, 2)

        return {
            "images": images,
            "estimated_cost_usd": estimated_cost,
        }

    def run(
        self,
        prompts: List[str],
        size: str = "1024x1024",
        quality: str = "standard",
        output_dir: Optional[Path] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate images using OpenAI Images API.
        """

        if output_dir is None:
            output_dir = Path("engine/frames/openai")

        output_dir.mkdir(parents=True, exist_ok=True)

        image_paths: List[Path] = []

        for idx, prompt in enumerate(prompts, start=1):
            result = self.client.images.generate(
                model="gpt-image-1",
                prompt=prompt,
                size=size,
                quality=quality,
            )

            image_base64 = result.data[0].b64_json
            image_bytes = b64decode(image_base64)

            out_path = output_dir / f"frame_{idx:03d}.png"
            out_path.write_bytes(image_bytes)
            image_paths.append(out_path)

        return {
            "output": {
                "image_paths": image_paths,
            },
            "metadata": {
                "provider": self.name,
                "size": size,
                "quality": quality,
            },
            "cost": {
                "provider": self.name,
                # Actual cost captured later
                "usd": None,
            },
        }


# Register provider on import
registry.register("image", OpenAIImageProvider())
