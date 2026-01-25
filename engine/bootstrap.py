"""Provider bootstrap.

The provider registry is populated by side-effect on import. This module
centralizes those imports so higher layers (engine interface, CrewAI tools)
can reliably resolve providers by name without importing vendor modules.
"""

from __future__ import annotations


def ensure_default_providers_loaded() -> None:
    # Importing these modules registers the providers into `engine.core.registry.registry`.
    # Keep these imports local to avoid heavy imports at module import time.
    from engine.providers.image import openai as _image_openai  # noqa: F401
    from engine.providers.voice import openai as _voice_openai  # noqa: F401
    from engine.providers.bgm import pixabay as _bgm_pixabay  # noqa: F401
    from engine.providers.assembly import ffmpeg as _assembly_ffmpeg  # noqa: F401

    # Optional: script providers may be used by the Crew pipeline as well.
    try:
        from engine.providers.script import openai as _script_openai  # noqa: F401
    except Exception:
        # Script generation is not required for the MP4+SRT production toolchain.
        pass
