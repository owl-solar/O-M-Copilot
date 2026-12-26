"""Demo data in its own folder: invented manuals, a synthetic fault log, invented feedback.

``prepare`` creates what is missing and points the tool at that folder through the same environment
variables a user would set, so nothing of the demo mixes with real manuals, orders or feedback.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from . import config, demo_manuals
from .corpus import load_documents
from .events import group, read_log
from .feedback import synthetic
from .synth import code_pool, generate, write_csv
from .workorder import build

DEFAULT_DIR = "data/demo"
EVENTS = 600
SEED = 42
MARKER = "demo.marker"  # only a folder with this file is ever deleted by reset


def environment(folder: Path) -> dict[str, str]:
    return {
        "OM_COPILOT_DEMO": "1",
        "OM_COPILOT_RAW_DIR": str(folder / "manuals"),
        "OM_COPILOT_LOG": str(folder / "faults.csv"),
        "OM_COPILOT_WORKORDERS": str(folder / "workorders"),
        "OM_COPILOT_FEEDBACK": str(folder / "feedback.jsonl"),
        "OM_COPILOT_DEMO_FEEDBACK": str(folder / "feedback_synthetic.jsonl"),
        "OM_COPILOT_LOCAL_CONFIG": str(folder / "config.json"),
    }


def _config() -> dict:
    entries = demo_manuals.MODELS.values()
    return {"models": [{"match": match, "model": model} for match, model, _ in entries],
            "rated_kw": {model: kw for _, model, kw in entries}}


def reset(folder: str | Path) -> None:
    folder = Path(folder)
    if not folder.is_dir():
        return
    if not (folder / MARKER).is_file():
        raise ValueError(f"{folder} was not created by the demo: nothing deleted")
    shutil.rmtree(folder)


def prepare(folder: str | Path = DEFAULT_DIR, *, events: int = EVENTS, seed: int = SEED) -> dict[str, str]:
    """Create the missing demo files and set the environment. Returns the variables that were set."""
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / MARKER).write_text("Demo data of om-copilot: safe to delete.\n", encoding="utf-8")
    env = environment(folder)
    os.environ.update(env)

    (folder / "config.json").write_text(json.dumps(_config(), indent=1) + "\n", encoding="utf-8")
    config._merged.cache_clear()
    manuals = folder / "manuals"
    if not all((manuals / name).is_file() for name in demo_manuals.MODELS):
        demo_manuals.write_manuals(manuals)

    log, verdicts = folder / "faults.csv", folder / "feedback_synthetic.jsonl"
    if not log.is_file() or not verdicts.is_file():
        docs = load_documents(manuals)
        write_csv(generate(code_pool(docs), n=events, seed=seed), log)
        orders = [build(docs, i) for i in group(read_log(log).events)[:60]]
        lines = [json.dumps(r) for r in synthetic(orders, seed=seed)]
        verdicts.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return env
