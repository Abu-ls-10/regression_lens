import os

os.environ.setdefault("DEMO_RUNTIME", "zerogpu")
from regression_lens.demo.__main__ import main

main()
