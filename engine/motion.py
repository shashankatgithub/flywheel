import cv2
import subprocess
import tempfile
from pathlib import Path
from abc import ABC, abstractmethod

class Transition(ABC):
    """
    Base class for all transitions.
    A transition consumes two clips and produces one output clip.
    """

    name = "base"

    # semantic metadata (for planner / LLM later)
    emotional_intensity = "neutral"
    motion = "none"
    energy = "neutral"

    # duration constraints (seconds)
    min_duration = 0.0
    max_duration = 0.0

    def validate(self, left_clip: Path, right_clip: Path, fps: int, duration: float):
        if not left_clip.exists():
            raise FileNotFoundError(left_clip)
        if not right_clip.exists():
            raise FileNotFoundError(right_clip)
        if fps <= 0:
            raise ValueError("fps must be > 0")
        if not (self.min_duration <= duration <= self.max_duration):
            raise ValueError(
                f"{self.name} duration must be between "
                f"{self.min_duration} and {self.max_duration}"
            )

    @abstractmethod
    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float,
    ) -> None:
        """
        Must write output_clip to disk.
        Must not modify input clips.
        """
        pass

class CutTransition(Transition):
    """
    Hard cut between clips (classic concat).
    """

    name = "cut"
    emotional_intensity = "neutral"
    motion = "none"
    energy = "sharp"

    min_duration = 0.0
    max_duration = 0.0

    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float = 0.0,
    ) -> None:
        self.validate(left_clip, right_clip, fps, duration)

        concat_txt = output_clip.with_suffix(".txt")

        with concat_txt.open("w") as f:
            f.write(f"file '{left_clip.resolve()}'\n")
            f.write(f"file '{right_clip.resolve()}'\n")

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-r",
                str(fps),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output_clip),
            ],
            check=True,
        )

        concat_txt.unlink(missing_ok=True)

class CrossfadeTransition(Transition):
    """
    Smooth crossfade between two clips using ffmpeg xfade.
    """

    name = "crossfade"
    emotional_intensity = "low"
    motion = "none"
    energy = "soft"

    min_duration = 0.3
    max_duration = 1.5

    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float = 0.5,
    ) -> None:
        self.validate(left_clip, right_clip, fps, duration)

        # 🔑 determine left clip duration (seconds)
        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(left_clip),
            ]
        )
        left_duration = float(probe.strip())

        offset = max(0.0, left_duration - duration)

        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(left_clip),
            "-i", str(right_clip),
            "-filter_complex",
            f"[0:v][1:v]xfade=transition=fade:duration={duration}:offset={offset}",
            "-r", str(fps),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_clip),
        ]

        subprocess.run(cmd, check=True)

class FadeToBlackTransition(Transition):
    """
    Fade to black, then fade in from black.
    """

    name = "fade_black"
    emotional_intensity = "medium"
    motion = "none"
    energy = "soft"

    min_duration = 0.5
    max_duration = 2.0

    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float = 1.0,
    ) -> None:
        self.validate(left_clip, right_clip, fps, duration)

        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(left_clip),
            ]
        )
        left_duration = float(probe.strip())

        half = duration / 2
        offset = max(0.0, left_duration - duration)

        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(left_clip),
            "-i", str(right_clip),
            "-filter_complex",
            (
                f"[0:v]fade=t=out:st={offset}:d={half}[v0];"
                f"[1:v]fade=t=in:st=0:d={half}[v1];"
                f"[v0][v1]concat=n=2:v=1:a=0"
            ),
            "-r", str(fps),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_clip),
        ]

        subprocess.run(cmd, check=True)

class SlideLeftTransition(Transition):
    """
    Slide next clip from right to left.
    """

    name = "slide_left"
    emotional_intensity = "medium"
    motion = "horizontal"
    energy = "dynamic"

    min_duration = 0.3
    max_duration = 1.0

    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float = 0.5,
    ) -> None:
        self.validate(left_clip, right_clip, fps, duration)

        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(left_clip),
            ]
        )
        left_duration = float(probe.strip())

        offset = max(0.0, left_duration - duration)

        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(left_clip),
            "-i", str(right_clip),
            "-filter_complex",
            (
                f"[0:v][1:v]"
                f"xfade=transition=slideleft:duration={duration}:offset={offset}"
            ),
            "-r", str(fps),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_clip),
        ]

        subprocess.run(cmd, check=True)

class ZoomBlendTransition(Transition):
    """
    Subtle zoom + dissolve blend.
    """

    name = "zoom_blend"
    emotional_intensity = "low"
    motion = "zoom"
    energy = "soft"

    min_duration = 0.5
    max_duration = 1.5

    def apply(
        self,
        left_clip: Path,
        right_clip: Path,
        output_clip: Path,
        fps: int,
        duration: float = 0.8,
    ) -> None:
        self.validate(left_clip, right_clip, fps, duration)

        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(left_clip),
            ]
        )
        left_duration = float(probe.strip())

        offset = max(0.0, left_duration - duration)

        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(left_clip),
            "-i", str(right_clip),
            "-filter_complex",
            (
                f"[1:v]scale=iw*1.05:ih*1.05,setsar=1[z];"
                f"[z][0:v]scale2ref=iw:ih[v1][base];"
                f"[base][v1]"
                f"xfade=transition=fade:duration={duration}:offset={offset}"
            ),
            "-r", str(fps),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_clip),
        ]

        subprocess.run(cmd, check=True)

def apply_zoom(image_path, output_path, fps=24, duration=3, zoom_factor=1.1):
    """
    Generate a zoom-in clip using ffmpeg (H.264, yuv420p).
    REQUIRED for xfade to work reliably.
    """

    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")

    h, w, _ = img.shape
    total_frames = fps * duration

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Generate zoom frames
        for i in range(total_frames):
            t = i / max(total_frames - 1, 1)
            scale = 1.0 + (zoom_factor - 1.0) * t
            resized = cv2.resize(img, None, fx=scale, fy=scale)
            rh, rw, _ = resized.shape
            x = (rw - w) // 2
            y = (rh - h) // 2
            frame = resized[y:y + h, x:x + w]
            cv2.imwrite(str(tmpdir / f"frame_{i:05d}.png"), frame)

        # Encode using ffmpeg (THIS IS THE KEY)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-framerate", str(fps),
                "-i", str(tmpdir / "frame_%05d.png"),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                str(output_path),
            ],
            check=True,
        )

def crossfade_clips(clips, output_path, fps=24, transition_duration=0.5):
    """
    Crossfade clips using ffmpeg xfade.
    """

    if len(clips) == 1:
        clips[0].replace(output_path)
        return

    cmd = ["ffmpeg", "-y"]
    for clip in clips:
        cmd += ["-i", str(clip)]

    filters = []
    offset = 0.0
    last = "[0:v]"

    for i in range(1, len(clips)):
        cap = cv2.VideoCapture(str(clips[i - 1]))
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        cap.release()
        clip_duration = frames / fps

        offset += clip_duration - transition_duration

        nxt = f"[{i}:v]"
        out = f"[v{i}]"

        filters.append(
            f"{last}{nxt}"
            f"xfade=transition=fade:duration={transition_duration}:offset={offset}"
            f"{out}"
        )
        last = out

    filter_complex = ";".join(filters)

    cmd += [
        "-filter_complex", filter_complex,
        "-map", last,
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        str(output_path),
    ]

    subprocess.run(cmd, check=True)

# -------------------------------------------------------------------
# Transition Registry
# -------------------------------------------------------------------

TRANSITION_REGISTRY = {
    CutTransition.name: CutTransition,
    CrossfadeTransition.name: CrossfadeTransition,
    FadeToBlackTransition.name: FadeToBlackTransition,
    SlideLeftTransition.name: SlideLeftTransition,
    ZoomBlendTransition.name: ZoomBlendTransition,
}

def get_transition(name: str) -> Transition:
    """
    Return a Transition instance by name.
    """
    if name not in TRANSITION_REGISTRY:
        raise ValueError(f"Unknown transition: {name}")
    return TRANSITION_REGISTRY[name]()

def list_transitions():
    """
    List all available transition names.
    """
    return list(TRANSITION_REGISTRY.keys())