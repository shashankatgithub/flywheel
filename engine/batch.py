import sys
from pathlib import Path
from datetime import datetime
from engine.run import run_story


def load_ideas(path: Path):
    ideas = []
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            ideas.append(line)
    return ideas


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 -m engine.batch ideas.txt [--fresh] [--style <style>]")
        sys.exit(1)

    ideas_file = Path(sys.argv[1])
    if not ideas_file.exists():
        print(f"❌ Ideas file not found: {ideas_file}")
        sys.exit(1)

    fresh = "--fresh" in sys.argv

    style = "cinematic"
    if "--style" in sys.argv:
        idx = sys.argv.index("--style")
        if idx + 1 < len(sys.argv):
            style = sys.argv[idx + 1]

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    runs_root = Path("runs") / run_id
    runs_root.mkdir(parents=True, exist_ok=True)

    print(f"📁 Output root: {runs_root.resolve()}")

    ideas = load_ideas(ideas_file)
    if not ideas:
        print("❌ No valid ideas found in file")
        sys.exit(1)

    print(f"🚀 Starting batch run: {len(ideas)} ideas | style={style} | fresh={fresh}")

    for idx, idea in enumerate(ideas, start=1):
        print(f"\n🎬 [{idx}/{len(ideas)}] Generating video for idea:")
        print(f"    {idea}")

        try:
            idea_dir = runs_root / f"idea_{idx:02d}"
            idea_dir.mkdir(parents=True, exist_ok=True)

            run_story(
                story=None,   # storyboard agent handles idea internally
                fresh=fresh,
                style=style,
                output_dir=idea_dir,
            )
        except Exception as e:
            print(f"⚠️ Failed for idea: {idea}")
            print(e)

    print("\n✅ Batch run complete")


if __name__ == "__main__":
    main()