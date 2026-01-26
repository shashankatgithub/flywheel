from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


_SCENE_RE = re.compile(r"\[Scene\s*(\d+)\s*:\s*([^\]]+)\]", re.IGNORECASE)
_SPEAKER_LINE_RE = re.compile(
    r"^\s*\*\*(Narrator)\s*:?\*\*\s*:?\s*(.*)\s*$",
    re.IGNORECASE,
)


class CreateScenesInput(BaseModel):
    script_path: Optional[str] = Field(
        None,
        description="Path to a markdown script file containing [Scene N: ...] blocks.",
    )
    script_markdown: Optional[str] = Field(
        None,
        description="Raw markdown content (alternative to script_path).",
    )
    shots_per_scene: int = Field(
        2,
        description="How many interrelated images to plan per scene (e.g., 2 -> A/B).",
        ge=1,
        le=4,
    )


class CreateScenesTool(BaseTool):
    name: str = "Create Scenes"
    description: str = (
        "Parses a markdown script into a structured storyboard with per-scene narration and multiple interrelated shot prompts. "
        "Returns JSON with narration_text + scenes[]."
    )
    args_schema: Type[BaseModel] = CreateScenesInput

    def _run(
        self,
        script_path: Optional[str] = None,
        script_markdown: Optional[str] = None,
        shots_per_scene: int = 2,
    ) -> str:
        md = (script_markdown or "").strip()
        if not md:
            if not script_path:
                raise ValueError("Provide script_path or script_markdown")
            md = Path(script_path).read_text(encoding="utf-8")

        scenes = _SCENE_RE.findall(md)
        if not scenes:
            raise ValueError("No [Scene N: ...] blocks found")

        # Build a per-scene narration map by scanning lines and tracking active scene.
        scene_narration: dict[int, List[str]] = {int(n): [] for n, _ in scenes}
        current_scene: Optional[int] = None
        for raw_line in md.splitlines():
            m_scene = _SCENE_RE.search(raw_line)
            if m_scene:
                current_scene = int(m_scene.group(1))
                continue
            m = _SPEAKER_LINE_RE.match(raw_line)
            if not m or current_scene is None:
                continue
            text = (m.group(2) or "").strip()
            if text.startswith(('"', "\u201c")):
                text = text[1:]
            if text.endswith(('"', "\u201d")):
                text = text[:-1]
            text = text.strip()
            if text:
                scene_narration.setdefault(current_scene, []).append(text)

        all_narration_parts: List[str] = []
        out_scenes: List[dict] = []

        for n_str, desc in scenes:
            n = int(n_str)
            desc = desc.strip()
            narration = " ".join(scene_narration.get(n, [])).strip()
            if narration:
                all_narration_parts.append(narration)

            # Create multiple interrelated shots per scene.
            # A = establishing, B = closer detail / transition beat, etc.
            letters = ["A", "B", "C", "D"]
            shots: List[dict] = []
            for i in range(min(shots_per_scene, len(letters))):
                letter = letters[i]
                shot_id = f"scene{n:02d}-{letter}"

                if letter == "A":
                    shot_prompt = (
                        f"{desc}. Establishing shot. Vertical 9:16, cinematic, high detail, devotional atmosphere, "
                        "consistent character/style with adjacent shots, no on-screen text."
                    )
                elif letter == "B":
                    shot_prompt = (
                        f"{desc}. Close-up / detail shot to create a smooth transition from the previous shot. "
                        "Vertical 9:16, cinematic, match lighting and palette, no on-screen text."
                    )
                else:
                    shot_prompt = (
                        f"{desc}. Alternate angle cutaway for pacing. Vertical 9:16, cinematic, "
                        "keep continuity, no on-screen text."
                    )

                shots.append({"shot_id": shot_id, "prompt": shot_prompt, "scene": n})

            out_scenes.append(
                {
                    "scene": n,
                    "scene_id": f"scene{n:02d}",
                    "description": desc,
                    "narration": narration,
                    "shots": shots,
                }
            )

        narration_text = " ".join([p for p in all_narration_parts if p]).strip()
        if not narration_text:
            raise ValueError("No narration lines found")

        storyboard = {
            "narration_text": narration_text,
            "scenes": out_scenes,
            "shots": [s for sc in out_scenes for s in sc["shots"]],
        }
        return json.dumps(storyboard, ensure_ascii=False, indent=2)
