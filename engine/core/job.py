from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class JobSpec:
    """
    Immutable specification of WHAT to generate.
    Produced by decision engine (LLM / CrewAI).
    Consumed by execution engine.
    """

    # Per-step decisions
    script: Optional[Dict[str, Any]] = None
    voice: Optional[Dict[str, Any]] = None
    image: Optional[Dict[str, Any]] = None
    bgm: Optional[Dict[str, Any]] = None
    stock_video: Optional[Dict[str, Any]] = None
    duration_seconds: Optional[int] = None