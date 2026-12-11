"""docs/preset.js (StreetComplete preset links on the site): runs tests/preset_link.test.js in node."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_preset_links_in_node():
    r = subprocess.run(["node", "--test", str(ROOT / "tests" / "preset_link.test.js")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
