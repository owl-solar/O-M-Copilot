"""Entry point of the public demo (Streamlit Community Cloud): invented manuals only, no paid calls."""
import os
import runpy
import tempfile
from pathlib import Path

import om_copilot
from om_copilot import demo

os.environ["OM_COPILOT_PUBLIC"] = "1"
demo.prepare(Path(tempfile.gettempdir()) / "om-copilot-demo")
runpy.run_path(str(Path(om_copilot.__file__).with_name("ui.py")), run_name="__main__")
