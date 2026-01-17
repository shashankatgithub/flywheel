from pathlib import Path
from typing import Optional


def load_script(script_path: Path) -> Optional[str]:
    if script_path.exists() and script_path.stat().st_size > 0:
        return script_path.read_text().strip()
    return None


def save_script(script_path: Path, script: str) -> None:
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(script.strip() + "\n")