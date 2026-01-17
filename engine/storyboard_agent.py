def storyboard_agent(idea: str, beats: int = 4):
    """
    Convert a high-level idea or narration into visual beats.
    Deterministic, rule-based.
    """

    base_shots = [
        "Wide establishing shot, cinematic composition",
        "Medium shot of the main subject, shallow depth of field",
        "Close-up conveying emotion, dramatic lighting",
        "Closing wide shot with motion or transition, film still",
    ]

    shots = []
    for i in range(min(beats, len(base_shots))):
        shots.append(f"{base_shots[i]}. {idea}")

    return shots