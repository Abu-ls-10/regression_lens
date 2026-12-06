"""Run the local owner UI bridge; pass --enable-capture and/or --enable-verification."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    import truststore
except ImportError:
    pass
else:
    truststore.inject_into_ssl()

from regression_lens.demo.private_space import main

if __name__ == "__main__":
    main()
