from pathlib import Path
import math
import subprocess


def get_audio_duration(audio_path: Path) -> float:
    """
    Return audio duration in seconds.
    """
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ]
    )
    return float(out.strip())


def format_ts(seconds: float) -> str:
    ms = int((seconds - int(seconds)) * 1000)
    s = int(seconds) % 60
    m = (int(seconds) // 60) % 60
    h = int(seconds) // 3600
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def generate_srt(
    script: str,
    audio_path: Path,
    output_path: Path,
    max_chars: int = 70,
):
    """
    Generate a simple SRT file by evenly distributing captions
    across the audio duration.
    """

    lines = [
        l.strip()
        for l in script.replace("\n", " ").split(".")
        if l.strip()
    ]

    duration = get_audio_duration(audio_path)
    chunk_time = duration / max(len(lines), 1)

    with output_path.open("w") as f:
        for i, text in enumerate(lines, start=1):
            start = (i - 1) * chunk_time
            end = min(i * chunk_time, duration)

            f.write(f"{i}\n")
            f.write(f"{format_ts(start)} --> {format_ts(end)}\n")
            f.write(text + "\n\n")