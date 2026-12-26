"""The demo runs on invented manuals only, so these tests need no real manual and no API key."""
import os
from pathlib import Path

import pytest

from om_copilot import demo
from om_copilot.corpus import load_documents
from om_copilot.events import group, read_log
from om_copilot.workorder import build

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _own_environment(monkeypatch):
    """``prepare`` writes environment variables: put them back after each test."""
    for name in (*demo.environment(Path(".")), "OM_COPILOT_PUBLIC"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)


def test_invented_manuals_are_read_and_give_work_orders(tmp_path):
    env = demo.prepare(tmp_path / "demo", events=120)
    docs = load_documents(env["OM_COPILOT_RAW_DIR"])
    assert sorted(len(d.data["fault_codes"]) for d in docs) == [9, 14]
    orders = [build(docs, i) for i in group(read_log(env["OM_COPILOT_LOG"]).events)]
    assert all(o.found and o.steps and o.loss_eur_per_day > 0 for o in orders)
    assert {"P1", "P3"} <= {o.priority for o in orders}


def test_reset_deletes_only_a_demo_folder(tmp_path):
    other = tmp_path / "mine"
    other.mkdir()
    with pytest.raises(ValueError):
        demo.reset(other)
    assert other.is_dir()
    demo.prepare(tmp_path / "demo", events=50)
    demo.reset(tmp_path / "demo")
    assert not (tmp_path / "demo").exists()


def test_public_page_shows_incidents_and_no_paid_button(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    demo.prepare(tmp_path / "demo", events=60)
    monkeypatch.setenv("OM_COPILOT_PUBLIC", "1")
    at = AppTest.from_file(str(ROOT / "src" / "om_copilot" / "ui.py"), default_timeout=60).run()
    assert not at.exception
    assert not [b for b in at.button if b.label == "Ask"]
    assert "fault_name" in at.dataframe[0].value.columns

    next(b for b in at.button if b.label == "Save as draft").click().run()
    assert not at.exception
    assert not list(Path(os.environ["OM_COPILOT_WORKORDERS"]).glob("*.json"))  # saved in the visitor's folder
