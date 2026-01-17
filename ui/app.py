import streamlit as st
import subprocess
import tempfile
from pathlib import Path

def is_ui_log(line: str) -> bool:
    """
    Return True if this line should be shown in the UI.
    Only high-signal application logs are included.
    """
    return line.startswith(("♻️", "✍️", "🎬", "🚀", "🧠", "🖼️"))

# -----------------------------
# Page config
# -----------------------------
st.set_page_config(
    page_title="🎬 Video Factory",
    layout="wide",
)

st.title("🎬 Autonomous Video Factory")

# -----------------------------
# Mode selector
# -----------------------------
mode = st.radio(
    "Run mode",
    ["Single Run", "Batch Run"],
    horizontal=True,
)

st.divider()

# -----------------------------
# Common parameters
# -----------------------------
col1, col2, col3 = st.columns(3)

with col1:
    style = st.selectbox(
        "Style",
        ["cinematic", "nostalgic", "documentary"],
        index=1,
    )

with col2:
    minutes = st.number_input(
        "Duration (minutes)",
        min_value=1,
        max_value=20,
        value=8,
        step=1,
    )

with col3:
    fresh = st.checkbox(
        "Fresh run (ignore cache)",
        value=False,
        help="Forces regeneration of script / frames / audio",
    )

st.divider()

# -----------------------------
# Mode-specific inputs
# -----------------------------
idea = None
ideas_text = None

if mode == "Single Run":
    idea = st.text_input(
        "Idea",
        placeholder="A nostalgic journey home by train",
    )
else:
    ideas_text = st.text_area(
        "Ideas (one per line)",
        height=220,
        placeholder=(
            "A nostalgic journey home by train\n"
            "A lonely walk through an empty city at night\n"
            "Memories of childhood summers"
        ),
    )

st.divider()

# -----------------------------
# Command builder
# -----------------------------
def build_run_command():
    cmd = [
        "python3",
        "-m",
        "engine.run",
        "--long",
        "--minutes",
        str(minutes),
        "--style",
        style,
    ]
    if fresh:
        cmd.append("--fresh")
    return cmd


def build_batch_command(ideas_file: Path):
    cmd = [
        "python3",
        "-m",
        "engine.batch",
        str(ideas_file),
        "--long",
        "--minutes",
        str(minutes),
        "--style",
        style,
    ]
    if fresh:
        cmd.append("--fresh")
    return cmd


# -----------------------------
# Run buttons
# -----------------------------
if mode == "Single Run":
    if st.button("▶ Run", type="primary", disabled=not idea):
        cmd = build_run_command()

        st.subheader("Executing command")
        st.code(" ".join(cmd), language="bash")

        log_placeholder = st.empty()
        log_lines = []

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        for line in iter(process.stdout.readline, ""):
            if not line:
                break

            # Always print to terminal
            print(line, end="")

            # Only show selected lines in UI
            if is_ui_log(line):
                log_lines.append(line.rstrip())
                log_placeholder.text("\n".join(log_lines[-20:]))

        process.wait()

else:
    if st.button("▶ Run Batch", type="primary", disabled=not ideas_text.strip()):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".txt",
            delete=False,
        ) as f:
            f.write(ideas_text.strip() + "\n")
            ideas_file = Path(f.name)

        cmd = build_batch_command(ideas_file)

        st.subheader("Executing command")
        st.code(" ".join(cmd), language="bash")

        log_placeholder = st.empty()
        log_lines = []

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        for line in iter(process.stdout.readline, ""):
            if not line:
                break

            # Always print to terminal
            print(line, end="")

            # Only show selected lines in UI
            if is_ui_log(line):
                log_lines.append(line.rstrip())
                log_placeholder.text("\n".join(log_lines[-20:]))

        process.wait()