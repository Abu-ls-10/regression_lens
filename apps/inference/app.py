import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
os.environ.setdefault("DEMO_RUNTIME", "zerogpu")
from regression_lens.demo.__main__ import main

main()
