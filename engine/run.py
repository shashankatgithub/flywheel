import subprocess
from pathlib import Path
from typing import Optional
import os
from dotenv import load_dotenv
load_dotenv()

from engine.image_gen import generate_image
from engine.motion import apply_zoom
from engine.script_agent import generate_script_package
from engine.storyboard_agent import storyboard_agent
from engine.audio.voice import generate_voiceover
from engine.script_store import load_script, save_script
from engine.transitions.planner import plan_transitions
from engine.transitions.renderer import render_timeline
from engine.captions.srt import generate_srt
from engine.orchestration.cost_simulator import simulate_job
from engine.core import JobSpec
from engine.providers.voice.openai import OpenAIVoiceProvider
from engine.providers.image.sd_local import StableDiffusionLocalProvider
from engine.providers.bgm.pixabay import PixabayBGMProvider
from engine.providers.script.openai import OpenAIScriptProvider
from engine.core.registry import registry

registry.register("script", OpenAIScriptProvider())
registry.register("voice", OpenAIVoiceProvider())
registry.register("image", StableDiffusionLocalProvider())
registry.register("bgm", PixabayBGMProvider())

def print_invoice(invoice):
    print("\n🧾 Estimated Cost & Time")
    print("─" * 60)
    for item in invoice["breakdown"]:
        mins = item.get("estimated_seconds", 0) / 60
        print(
            f'{item["step"]:<12}'
            f'{item["provider"]:<15}'
            f'${item["estimated_usd"]:<8.2f}'
            f'{mins:.1f} min'
        )
    print("─" * 60)
    print(f'TOTAL COST: ${invoice["total_usd"]:.2f}')
    print(f'ESTIMATED TIME: {invoice.get("total_seconds", 0) / 60:.1f} min')

STYLE_PROFILES = {
    "cinematic": {
        "prompt_suffix": "cinematic lighting, film still, shallow depth of field",
        "steps": 18,
        "guidance": 7.5,
    },
    "nostalgic": {
        "prompt_suffix": "warm tones, nostalgic mood, soft light, film grain",
        "steps": 18,
        "guidance": 7.0,
    },
    "dramatic": {
        "prompt_suffix": "high contrast lighting, dramatic shadows, intense mood",
        "steps": 22,
        "guidance": 7.0,
    },
}

VIDEO_FPS = 24

def approval_gate(job_spec):
    invoice = simulate_job(job_spec)

    print_invoice(invoice)

    if invoice["warnings"]:
        print("\n⚠️ Warnings:")
        for w in invoice["warnings"]:
            print(f" - {w}")

    choice = input("\nProceed with execution? (y/N): ").strip().lower()
    if choice != "y":
        print("❌ Execution cancelled by user")
        return False

    return True

def run_story(
    *,
    story=None,
    fresh: bool = False,
    style: str = "cinematic",
    output_dir: Optional[Path] = None,
    long: bool = False,
    minutes: int = 8,
    burn_captions: bool = False,
):
    from datetime import datetime

    BASE_DIR = Path(__file__).resolve().parent.parent
    RUNS_DIR = BASE_DIR / "runs"
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    if output_dir is None:
        run_id = datetime.now().strftime("run_%Y%m%d_%H%M%S")
        output_dir = RUNS_DIR / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

    narration = None

    # Script persistence
    script_path = output_dir / "script.txt" if output_dir is not None else None

    if story is None and long:
        idea = "A nostalgic journey home by train"

        existing_script = load_script(script_path)

        if existing_script:
            print("♻️  Reusing existing script")
            narration = existing_script
            pkg = generate_script_package(
                idea=idea,
                minutes=minutes,
                beats=max(30, minutes * 5),
                script_override=existing_script,
            )
        else:
            print("✍️  Generating new script via LLM")
            pkg = generate_script_package(
                idea=idea,
                minutes=minutes,
                beats=max(30, minutes * 5),
            )
            narration = pkg["full_script"]
            save_script(script_path, narration)

        raw_beats = pkg["beats"]

        # Normalize beats into a flat list of visual prompts
        if isinstance(raw_beats, list):
            story = [str(b).strip() for b in raw_beats if str(b).strip()]
        elif isinstance(raw_beats, dict):
            story = [str(v).strip() for v in raw_beats.values() if str(v).strip()]
        else:
            story = [s.strip() for s in str(raw_beats).split("\n") if s.strip()]

        print(f"🧩 Visual beats resolved: {len(story)}")

        # Safety: long videos must have many visual beats
        if long and len(story) < 20:
            print(f"⚠️  Only {len(story)} beats found for long video — expanding beats")
            expanded = []
            for beat in story:
                expanded.extend([
                    beat,
                    f"{beat}, wider view",
                    f"{beat}, closer detail",
                    f"{beat}, cinematic angle",
                ])
            story = expanded

            print(f"🧩 Expanded visual beats to {len(story)}")

    if story is None:
        idea = "A nostalgic journey home by train"
        story = storyboard_agent(idea, beats=4)
        narration = " ".join(story)

    style_cfg = STYLE_PROFILES.get(style, STYLE_PROFILES["cinematic"])

    frames_dir = output_dir / "frames"
    clips_dir = output_dir / "clips"
    audio_dir = output_dir / "audio"

    frames_dir.mkdir(parents=True, exist_ok=True)
    clips_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)

    assert len(story) > 5, f"Story too short: only {len(story)} beats"

    existing_frames = sorted(frames_dir.glob("frame_*.png"))
    clips = []

    # Determine expected number of visual beats
    if isinstance(story, list):
        expected_frames = len(story)
    elif isinstance(story, dict) and "beats" in story:
        expected_frames = len(story["beats"])
    else:
        # Fallback: long-form scripts should have many beats
        expected_frames = max(30, minutes * 5)

    assert expected_frames > 1, "Expected frames must be > 1 for long videos"

    reuse_frames = (
        existing_frames
        and len(existing_frames) >= expected_frames
        and not fresh
    )

    if reuse_frames:
        print(
            f"♻️  Reusing {len(existing_frames)} existing frames "
            f"(expected {expected_frames})"
        )

        for i, image_path in enumerate(existing_frames[:expected_frames], start=1):
            clip_path = clips_dir / f"clip_{i:03d}.mp4"
            apply_zoom(image_path, clip_path, fps=VIDEO_FPS, duration=3)
            clips.append(clip_path)
    else:
        if fresh:
            for f in frames_dir.glob("*"):
                f.unlink()
            for c in clips_dir.glob("*"):
                c.unlink()

        if existing_frames:
            print(
                f"⚠️  Found only {len(existing_frames)} frames for "
                f"{expected_frames} beats — generating missing frames"
            )

        for i, prompt in enumerate(story, start=1):
            frame_path = frames_dir / f"frame_{i:03d}.png"

            if frame_path.exists():
                image_path = frame_path
            else:
                styled_prompt = f"{prompt}. {style_cfg['prompt_suffix']}"
                image_path = generate_image(
                    styled_prompt,
                    frame_id=i,
                    seed=None if fresh else (100 + i),
                    steps=style_cfg["steps"],
                    guidance=style_cfg["guidance"],
                    output_dir=frames_dir,
                )

            clip_path = clips_dir / f"clip_{i:03d}.mp4"
            apply_zoom(image_path, clip_path, fps=VIDEO_FPS, duration=3)
            clips.append(clip_path)

    final_video = output_dir / "final.mp4"
    assert narration and narration.strip(), "Narration is empty"

    print("🎞️  Planning transitions")
    transitions = plan_transitions(
        num_clips=len(clips),
        style=style,
        dry_run=True
    )

    print("🎬 Rendering timeline with transitions")
    render_timeline(
        clips=clips,
        transitions=transitions,
        output_path=final_video,
        fps=VIDEO_FPS,
    )

    voice_path = audio_dir / "voice.wav"

    if voice_path.exists():
        print("♻️  Reusing existing narration audio")
    else:
        voice_path = generate_voiceover(narration, audio_dir)

    # Always generate SRT captions (cached)
    srt_path = audio_dir / "captions.srt"
    if not srt_path.exists():
        print("📝 Generating captions (SRT)")
        generate_srt(
            script=narration,
            audio_path=voice_path,
            output_path=srt_path,
        )

    if voice_path and voice_path.exists():
        output_with_audio = output_dir / "output_with_audio.mp4"

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(final_video),
                "-i",
                str(voice_path),
                "-shortest",
                str(output_with_audio),
            ],
            check=True,
        )

        print(f"🎬 Final video with audio: {output_with_audio}")

        if burn_captions:
            final_with_captions = output_dir / "output_with_audio_captions.mp4"
            srt_path = audio_dir / "captions.srt"

            print("📝 Burning captions into video")

            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i", str(output_with_audio),
                    "-vf", f"subtitles={srt_path}",
                    "-c:a", "copy",
                    str(final_with_captions),
                ],
                check=True,
            )

            print(f"🎬 Final video with captions: {final_with_captions}")

            probe_target = final_with_captions
        else:
            probe_target = output_with_audio

        subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(probe_target),
            ],
            check=True,
        )
    else:
        print(f"🎬 Final video (no audio): {final_video}")

if __name__ == "__main__":
    import sys

    fresh = "--fresh" in sys.argv
    long = "--long" in sys.argv
    burn_captions = "--burn-captions" in sys.argv
    estimate = "--estimate" in sys.argv
    approve = "--approve" in sys.argv

    style = "cinematic"
    minutes = 8

    if "--style" in sys.argv:
        idx = sys.argv.index("--style")
        if idx + 1 < len(sys.argv):
            style = sys.argv[idx + 1]

    if "--minutes" in sys.argv:
        idx = sys.argv.index("--minutes")
        if idx + 1 < len(sys.argv):
            minutes = int(sys.argv[idx + 1])

    if estimate:
        job_spec = JobSpec(
            script={"provider": "openai"} if long else None,
            voice={"provider": "openai"},
            image={"provider": "sd_local"},
            bgm={"provider": "off"},
            stock_video=None,
            duration_seconds=minutes * 60,
        )

        invoice = simulate_job(job_spec)
        print_invoice(invoice)
        sys.exit(0)

    # Build JobSpec ONCE (used for estimate + approval)
    job_spec = JobSpec(
        script={"provider": "openai"} if long else None,
        voice={"provider": "openai"},
        image={"provider": "sd_local"},
        bgm={"provider": "off"},
        stock_video=None,
        duration_seconds=minutes * 60,
    )

    # Always simulate first
    invoice = simulate_job(job_spec)

    print_invoice(invoice)

    if estimate:
        sys.exit(0)

    # HARD approval gate (even for $0 cost)
    if not approve:
        confirm = input("\nProceed with execution? (y/N): ").strip().lower()
        if confirm != "y":
            print("❌ Execution cancelled by user")
            sys.exit(0)

    # ✅ EXECUTION STARTS ONLY HERE
    run_story(
        fresh=fresh,
        style=style,
        long=long,
        minutes=minutes,
        burn_captions=burn_captions,
    )