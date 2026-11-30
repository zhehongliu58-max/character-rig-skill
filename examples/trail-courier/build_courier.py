"""Build the Trail Courier with shared motion authoring and export tools."""

import sys
from pathlib import Path


DEMO = Path(__file__).resolve().parent
sys.path.insert(0, str(DEMO.parents[1] / "character-rig" / "scripts"))
from build_rig import build


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEMO / "result"
    build(DEMO / "layout.json", target)
