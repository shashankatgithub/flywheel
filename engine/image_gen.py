import torch
from diffusers import StableDiffusionPipeline
from pathlib import Path
from typing import Optional

OUTPUT_DIR = Path(__file__).resolve().parent / "frames"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

_PIPELINE: Optional[StableDiffusionPipeline] = None

def get_pipeline() -> StableDiffusionPipeline:
    global _PIPELINE

    if _PIPELINE is not None:
        return _PIPELINE

    print("🧠 Initializing Stable Diffusion pipeline (one-time)...")

    pipe = StableDiffusionPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        torch_dtype=torch.float16
    )

    pipe.to("mps")

    # Mac / low-RAM optimizations
    pipe.enable_attention_slicing()
    pipe.safety_checker = None

    torch.set_float32_matmul_precision("medium")

    _PIPELINE = pipe
    return _PIPELINE

def generate_image(
    prompt: str,
    frame_id: int,
    seed: Optional[int] = None,
    steps: int = 20,
    guidance: float = 7.5,
    output_dir: Optional[Path] = None,
):
    pipe = get_pipeline()

    if seed is None:
        seed = torch.seed()
        print(f"🎲 Random seed used for frame {frame_id}: {seed}")

    generator = torch.Generator("mps").manual_seed(seed)

    result = pipe(
        prompt=prompt,
        num_inference_steps=steps,
        guidance_scale=guidance,
        generator=generator,
    )

    image = result.images[0]
    
    if output_dir is None:
        output_dir = OUTPUT_DIR

    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"frame_{frame_id:03d}.png"
    
    image.save(path)

    print(f"🖼️  Saved frame {frame_id}: {path}")
    return path

if __name__ == "__main__":
    generate_image(
        prompt="A cinematic wide shot of a quiet railway platform at dawn, film still",
        frame_id=1,
    )