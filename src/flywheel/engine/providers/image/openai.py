from __future__ import annotations

import json
import logging
import os
from base64 import b64decode
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from openai import BadRequestError, OpenAI

from flywheel.engine.providers.image.base import ImageGenRequest, ImageProvider


logger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)


class OpenAIImageProvider(ImageProvider):
    name = "openai"

    def __init__(self, api_key: Optional[str] = None, *, model: Optional[str] = None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=api_key)
        self.model = model or os.getenv("FLYWHEEL_OPENAI_IMAGE_MODEL", "gpt-image-1")
        self.fallback_model = os.getenv("FLYWHEEL_OPENAI_IMAGE_FALLBACK_MODEL", "dall-e-3")

    def _normalize_for_model(self, *, model: str, size: str, quality: str) -> tuple[str, str]:
        model = (model or "").strip()
        size_norm = (size or "").strip().lower()
        quality_norm = (quality or "").strip().lower()

        if model == "gpt-image-1":
            # gpt-image-1 supported sizes/qualities
            if size_norm in {"1024x1792", "1080x1920", "9:16", "vertical"}:
                size_norm = "1024x1536"

            if quality_norm in {"standard", "default"}:
                quality_norm = "auto"
            elif quality_norm == "hd":
                quality_norm = "high"

            if size_norm not in {"1024x1024", "1024x1536", "1536x1024", "auto"}:
                raise ValueError(
                    f"Unsupported size '{size}'. Use one of: 1024x1024|1024x1536|1536x1024|auto"
                )
            if quality_norm not in {"low", "medium", "high", "auto"}:
                raise ValueError(
                    f"Unsupported quality '{quality}'. Use one of: low|medium|high|auto"
                )

            return size_norm, quality_norm

        # dall-e-3 (and dall-e-2) legacy-ish behavior
        if model in {"dall-e-3", "dall-e-2"}:
            # dall-e-3 supports 1024x1792 vertical.
            if size_norm in {"1024x1536", "vertical", "9:16", "1080x1920"}:
                size_norm = "1024x1792"

            if size_norm not in {"1024x1024", "1024x1792", "1792x1024"}:
                # safest fallback
                size_norm = "1024x1024"

            # Map new-style quality to dall-e-3 style.
            if quality_norm in {"auto", "low", "medium", "standard", "default"}:
                quality_norm = "standard"
            elif quality_norm in {"high", "hd"}:
                quality_norm = "hd"
            else:
                quality_norm = "standard"

            return size_norm, quality_norm

        # Unknown model: do not attempt to validate aggressively.
        return size_norm or size, quality_norm or quality

    def run(self, **kwargs) -> Dict[str, Any]:
        paths = self.generate(**kwargs)
        return {"output": {"image_paths": [str(p) for p in paths]}}

    def generate(
        self,
        requests: List[ImageGenRequest],
        *,
        output_dir: Path,
        size: str = "1024x1536",
        quality: str = "auto",
        style_guide: Optional[str] = None,
    ) -> List[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)

        style_prefix = (style_guide.strip() + "\n\n") if style_guide and style_guide.strip() else ""

        common_suffix = (
            "Vertical 9:16 composition. Cinematic lighting. Consistent color palette across scenes. "
            "No text, no captions, no watermarks."
        )

        out_paths: List[Path] = []
        for idx, req in enumerate(requests, start=1):
            prompt = f"{style_prefix}{req.prompt}\n\n{common_suffix}".strip()

            model = self.model
            size_norm, quality_norm = self._normalize_for_model(
                model=model,
                size=size,
                quality=quality,
            )

            try:
                result = self._generate_one(
                    model=model,
                    prompt=prompt,
                    size=size_norm,
                    quality=quality_norm,
                )
            except Exception as e:
                # Common case: org not verified for gpt-image-1.
                msg = str(e)
                if (
                    model == "gpt-image-1"
                    and "must be verified" in msg.lower()
                    and self.fallback_model
                ):
                    model = self.fallback_model
                    size_norm, quality_norm = self._normalize_for_model(
                        model=model,
                        size=size,
                        quality=quality,
                    )
                    result = self._generate_one(
                        model=model,
                        prompt=prompt,
                        size=size_norm,
                        quality=quality_norm,
                    )
                else:
                    raise

            image_bytes = self._extract_image_bytes(result)

            filename = (req.filename or "").strip() if getattr(req, "filename", None) else ""
            if filename:
                out_path = output_dir / filename
            else:
                out_path = output_dir / f"scene_{idx:03d}.png"
            out_path.write_bytes(image_bytes)
            out_paths.append(out_path)

        return out_paths

    def _generate_one(self, *, model: str, prompt: str, size: str, quality: str):
        """Generate a single image.

        The Images API can return either base64 JSON or a URL depending on parameters.
        We prefer base64 to avoid extra HTTP fetches.
        """

        kwargs: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "quality": quality,
        }

        # Prefer base64 responses where supported.
        try:
            logger.info(
                "OpenAI images.generate request body: %s",
                json.dumps({**kwargs, "response_format": "b64_json"}, ensure_ascii=False),
            )
            return self.client.images.generate(**{**kwargs, "response_format": "b64_json"})
        except TypeError:
            # SDK versions may not accept response_format as a kwarg.
            logger.info(
                "OpenAI images.generate request body: %s",
                json.dumps(kwargs, ensure_ascii=False),
            )
            return self.client.images.generate(**kwargs)
        except BadRequestError as e:
            # Some image backends reject response_format; fall back to default response.
            msg = str(e)
            if "unknown parameter" in msg.lower() and "response_format" in msg.lower():
                logger.info(
                    "OpenAI images.generate request body: %s",
                    json.dumps(kwargs, ensure_ascii=False),
                )
                return self.client.images.generate(**kwargs)
            raise

    def _extract_image_bytes(self, result: Any) -> bytes:
        if not getattr(result, "data", None):
            raise RuntimeError("OpenAI image response missing 'data'")

        first = result.data[0]
        image_b64 = getattr(first, "b64_json", None)
        if image_b64:
            return b64decode(image_b64)

        image_url = getattr(first, "url", None)
        if image_url:
            resp = requests.get(image_url, timeout=60)
            resp.raise_for_status()
            return resp.content

        revised_prompt = getattr(first, "revised_prompt", None)
        raise RuntimeError(
            "OpenAI image response missing both 'b64_json' and 'url'. "
            f"revised_prompt={revised_prompt!r}"
        )
