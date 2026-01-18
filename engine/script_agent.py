import os
from typing import List, Dict, Optional
from openai import OpenAI

DEFAULT_DURATION_MINUTES = 8
WORDS_PER_MINUTE = 130

_client = None

def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def estimate_word_count(minutes: int) -> int:
    return minutes * WORDS_PER_MINUTE


def build_prompt(idea: str, minutes: int) -> str:
    target_words = estimate_word_count(minutes)
    return f"""
You are a professional documentary narrator.

Write a spoken narration based on this idea:

\"\"\"{idea}\"\"\"

Requirements:
- About {target_words} words
- Calm, human, reflective tone
- Spoken narration (not an essay)
- Short paragraphs
- No headings, no emojis

Only output narration text.
""".strip()


def call_llm(prompt: str) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


def split_into_beats(script: str, beats: int) -> List[str]:
    sentences = [s.strip() for s in script.split(".") if s.strip()]
    chunk_size = max(1, len(sentences) // beats)

    chunks = []
    for i in range(0, len(sentences), chunk_size):
        chunk = ". ".join(sentences[i:i + chunk_size]).strip()
        if not chunk.endswith("."):
            chunk += "."
        chunks.append(chunk)

    return chunks[:beats]


def generate_script_package(
    idea: str,
    minutes: int = DEFAULT_DURATION_MINUTES,
    beats: int = 40,
    script_override: Optional[str] = None,
) -> Dict:
    if script_override and script_override.strip():
        script = script_override.strip()
    else:
        prompt = build_prompt(idea, minutes)
        script = call_llm(prompt)

    return {
        "idea": idea,
        "duration_minutes": minutes,
        "full_script": script,
        "beats": split_into_beats(script, beats),
    }