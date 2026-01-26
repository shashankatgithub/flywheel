from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class ScriptParseResult:
    narration_text: str
    scene_prompts: List[str]


_SCENE_RE = re.compile(r"\[Scene\s*(\d+)\s*:\s*([^\]]+)\]", re.IGNORECASE)
_SPEAKER_LINE_RE = re.compile(
    r"^\s*\*\*(Narrator)\s*:?\*\*\s*:?\s*(.*)\s*$",
    re.IGNORECASE,
)


def load_fixture_text() -> str:
    fixture = Path(__file__).resolve().parent / "fixtures" / "mahashivratri.md"
    return fixture.read_text(encoding="utf-8")


def parse_script(md: str) -> ScriptParseResult:
    # Scene prompts from [Scene N: ...]
    scenes = _SCENE_RE.findall(md)
    if not scenes:
        raise ValueError("No scenes found in script")

    scene_prompts: List[str] = []
    for _, desc in scenes:
        desc = desc.strip()
        # Keep prompt concise but visually directive.
        scene_prompts.append(
            f"{desc}. Vertical 9:16, cinematic, high detail, devotional atmosphere, no on-screen text."
        )

    # Narration: collect Narrator lines (everything spoken)
    narration_parts: List[str] = []
    for raw_line in md.splitlines():
        m = _SPEAKER_LINE_RE.match(raw_line)
        if not m:
            continue

        text = (m.group(2) or "").strip()

        # Strip surrounding quotes if present.
        if text.startswith(('"', "\u201c")):
            text = text[1:]
        if text.endswith(('"', "\u201d")):
            text = text[:-1]
        text = text.strip()

        if text:
            narration_parts.append(text)

    if not narration_parts:
        raise ValueError("No spoken lines found (Narrator)")

    narration_text = " ".join(narration_parts)
    return ScriptParseResult(narration_text=narration_text, scene_prompts=scene_prompts)
