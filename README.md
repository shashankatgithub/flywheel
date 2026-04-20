# 🎬 Flywheel — Multi-Agent AI Video Generation Pipeline

> *From a single idea to a fully styled video — orchestrated by a crew of specialized AI agents.*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![crewAI](https://img.shields.io/badge/Framework-crewAI-orange)](https://crewai.com)
[![PyTorch](https://img.shields.io/badge/Inference-PyTorch%20%2B%20MPS-red?logo=pytorch)](https://pytorch.org)
[![License](https://img.shields.io/badge/License-MIT-green)](#)

---

## What is Flywheel?

Flywheel is an **end-to-end agentic video generation system** that takes a one-line creative prompt and produces a fully rendered, style-directed video — with no human in the loop between input and output.

It is built on **crewAI**, a multi-agent orchestration framework, and runs ML inference locally using **PyTorch with Apple Silicon MPS acceleration**. Agents collaborate across planning, scripting, style direction, and rendering tasks, each with a defined role and memory context.

This project demonstrates what a production-grade agentic AI system looks like when built from first principles — not a wrapper around a single API call.

---

## Why It's Interesting

Most "AI video" demos call a hosted API and display the result. Flywheel is different:

- **Multi-agent orchestration** — specialized agents handle distinct phases of the pipeline (ideation → script → style → render). No monolithic prompt.
- **Local inference with MPS** — runs PyTorch models on Apple Silicon, not just cloud APIs. Real ML, on-device.
- **Knowledge-grounded agents** — a `knowledge/` layer provides agents with domain context, enabling more coherent, style-consistent outputs.
- **Batch processing** — designed to scale; process a file of ideas end-to-end in a single command.
- **Configurable style system** — `--style nostalgic`, `--style cinematic`, and more, each producing tonally distinct outputs.
- **Production-quality structure** — includes `tests/`, a `ui/` layer, and separate `engine` and `crew` modules with clean separation of concerns.

---

## Architecture

```
flywheel/
├── src/flywheel/
│   ├── config/
│   │   ├── agents.yaml       # Agent roles, goals, and LLM configs
│   │   └── tasks.yaml        # Task definitions and agent assignments
│   ├── crew.py               # Crew assembly: agents + task graph
│   └── main.py               # Entry points: run, train, replay, test
├── knowledge/                # Domain knowledge fed to agents at runtime
├── ui/                       # Front-end interface
├── tests/                    # Test suite
├── ideas.txt                 # Batch input: one idea per line
├── sanity_check.py           # PyTorch / MPS environment validation
└── pyproject.toml            # Dependency management via uv + hatchling
```

The system separates two layers:
- **Crew layer** (crewAI): agent orchestration, task delegation, memory, and tool use
- **Engine layer**: video generation and rendering, called by the crew as a tool

---

## Quick Start

### Prerequisites

- Python `>=3.10, <3.14`
- [uv](https://docs.astral.sh/uv/) for dependency management
- OpenAI API key (or compatible LLM provider)

### Install

```bash
pip install uv crewai
crewai install        # installs all project dependencies via uv
```

### Configure

Create a `.env` file in the project root:

```
OPENAI_API_KEY=your_key_here
```

### Validate your ML environment

```bash
python sanity_check.py
```

---

## Usage

### Single Video (quick mode)

```bash
python3 -m engine.run --fresh --style nostalgic
```

### Single Video (long-form, ~8 minutes)

```bash
python3 -m engine.run --long --minutes 8 --style nostalgic
```

### Batch Mode — process multiple ideas at once

```bash
# ideas.txt: one idea per line
python3 -m engine.batch ideas.txt --fresh --style cinematic
python3 -m engine.batch ideas.txt --long --minutes 10
```

**Example `ideas.txt`:**
```
A nostalgic journey home by train
A lonely night walk through an empty city
Returning to childhood memories during a festival
```

### crewAI native commands

```bash
crewai run           # run the crew
```

---

## Supported Styles

| Style | Description |
|---|---|
| `nostalgic` | Warm tones, slow pacing, memory-driven narration |
| `cinematic` | High contrast, dramatic cuts, film-quality composition |

More styles can be added by extending the agent configuration in `config/agents.yaml`.

---

## Design Principles

This project was built with a few opinionated choices:

**Agents over monoliths.** Each phase of video production (concept development, scripting, visual direction, rendering) is handled by a dedicated agent with its own role, goal, and backstory. This makes the system easier to debug, extend, and retrain independently.

**Knowledge-first context.** Rather than cramming style knowledge into prompts, domain context lives in a `knowledge/` directory and is injected at runtime. This keeps prompts clean and makes style updates trivial.

**Local-first inference.** Using PyTorch with MPS means the rendering pipeline runs on your machine. No round-trips to video generation APIs for every frame.

**Separation of concerns.** The `crew` knows nothing about rendering. The `engine` knows nothing about agents. They communicate through well-defined interfaces.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | crewAI 1.8.1 |
| LLM backbone | OpenAI (configurable) |
| ML inference | PyTorch + Apple MPS |
| Package management | uv + hatchling |
| Language | Python 3.10+ |

---

## About the Authors

Built by **Shashank Srivastava** and **Nirmit Srivastava**.

Shashank is a Senior Product Manager with 13+ years of experience who founded an AI-first Forward Deployed Engineering practice at Ethos, building LLM-powered agentic systems from the ground up. Flywheel is a side project that extends that hands-on work into generative media.

---

## Roadmap

- [ ] Web UI for idea submission and video preview
- [ ] Additional style presets (documentary, lo-fi, noir)
- [ ] Agent memory persistence across batch runs
- [ ] Integration with open-source video generation models (CogVideoX, Wan)
- [ ] REST API for external trigger support

---

## Contributing

PRs and issues are welcome. If you're extending the style system or adding a new agent, please update `config/agents.yaml` and add a corresponding test.

---

*Flywheel — because creative output should compound.*
