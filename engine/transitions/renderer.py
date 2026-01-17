from pathlib import Path
from typing import List, Dict

from engine.motion import get_transition


def render_timeline(
    clips: List[Path],
    transitions: List[Dict],
    output_path: Path,
    fps: int,
):
    """
    Apply transitions sequentially to produce a final video.

    clips: [c0, c1, c2, ...]
    transitions: [{"name": "...", "duration": ...}, ...]
    """

    if not clips:
        raise ValueError("No clips to render")

    if len(clips) == 1:
        clips[0].replace(output_path)
        return

    if len(transitions) != len(clips) - 1:
        raise ValueError("Transitions count must be len(clips) - 1")

    temp_dir = output_path.parent / "_timeline_tmp"
    temp_dir.mkdir(exist_ok=True)

    current = clips[0]

    for idx, spec in enumerate(transitions):
        next_clip = clips[idx + 1]
        temp_out = temp_dir / f"step_{idx}.mp4"

        transition = get_transition(spec["name"])

        transition.apply(
            left_clip=current,
            right_clip=next_clip,
            output_clip=temp_out,
            fps=fps,
            duration=spec.get("duration", 0.0),
        )

        current = temp_out

    current.replace(output_path)

    # cleanup
    for f in temp_dir.glob("*.mp4"):
        f.unlink()
    temp_dir.rmdir()