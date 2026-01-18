from pathlib import Path
from typing import Dict, Any, List, Optional

from engine.providers.image.base import ImageProvider
from engine.core.registry import registry

# Import existing Stable Diffusion image generator
from engine.image_gen import generate_image


class StableDiffusionLocalProvider(ImageProvider):
    """
    Local Stable Diffusion image provider.
    Wraps engine/image_gen.py without modifying it.
    """

    name = "sd_local"
    local = True

    def simulate(self, prompts: List[str], **kwargs) -> Dict[str, Any]:
        """
        Local SD has no direct $ cost.
        We still expose time/scale metadata for decision engines.
        """
        return {
            "images": len(prompts),
            "estimated_cost_usd": 0.0,
            "estimated_runtime": "slow" if len(prompts) > 5 else "medium",
        }

    def run(
        self,
        prompts: List[str],
        output_dir: Optional[Path] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate images using local Stable Diffusion.
        """

        if output_dir is None:
            output_dir = Path("engine/frames/sd_local")

        output_dir.mkdir(parents=True, exist_ok=True)

        # Delegate to existing SD implementation
        image_paths = generate_image(
            prompts=prompts,
            output_dir=output_dir,
            **kwargs,
        )

        return {
            "output": {
                "image_paths": image_paths,
            },
            "metadata": {
                "provider": self.name,
                "local": True,
            },
            "cost": {
                "provider": self.name,
                "usd": 0.0,
            },
        }


# Register provider on import
registry.register("image", StableDiffusionLocalProvider())
