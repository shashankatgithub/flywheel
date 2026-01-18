import random
from typing import List, Dict, Optional
from engine.motion import list_transitions


# ------------------------------------------------------------------
# Style → transition weights
# ------------------------------------------------------------------

STYLE_TRANSITION_WEIGHTS = {
    "nostalgic": {
        "cut": 0.15,
        "crossfade": 0.55,
        "zoom_blend": 0.2,
        "slide_left": 0.1,
    },
    "cinematic": {
        "cut": 0.25,
        "crossfade": 0.35,
        "slide_left": 0.25,
        "zoom_blend": 0.15,
    },
    "default": {
        "cut": 0.4,
        "crossfade": 0.3,
        "slide_left": 0.2,
        "zoom_blend": 0.1,
    },
}


# ------------------------------------------------------------------
# Duration heuristics per transition
# ------------------------------------------------------------------

TRANSITION_DURATIONS = {
    "cut": (0.0, 0.0),
    "crossfade": (0.4, 0.9),
    "slide_left": (0.3, 0.6),
    "zoom_blend": (0.5, 1.0),
}


# ------------------------------------------------------------------
# Planner
# ------------------------------------------------------------------

def plan_transitions(
    num_clips: int,
    style: str = "default",
    seed: Optional[int] = None,
    dry_run: bool = False,
) -> List[Dict]:
    """
    Returns a list of transition specs (length = num_clips - 1)
    """

    if num_clips < 2:
        return []

    if seed is not None:
        random.seed(seed)

    weights = STYLE_TRANSITION_WEIGHTS.get(style, STYLE_TRANSITION_WEIGHTS["default"])
    available = list_transitions()

    transitions = []

    for _ in range(num_clips - 1):
        name = random.choices(
            population=list(weights.keys()),
            weights=list(weights.values()),
            k=1,
        )[0]

        if name not in available:
            name = "cut"

        dmin, dmax = TRANSITION_DURATIONS[name]
        duration = random.uniform(dmin, dmax)

        transitions.append(
            {
                "name": name,
                "duration": round(duration, 2),
            }
        )

    if dry_run:
        print("🧠 Transition plan (dry run):")
        for i, t in enumerate(transitions):
            name = t["name"]
            dur = t["duration"]
            if dur > 0:
                print(f"  [{i:02d}] {name} ({dur}s)")
            else:
                print(f"  [{i:02d}] {name}")

    return transitions