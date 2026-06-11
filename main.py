#!/usr/bin/env python3
"""Root entry point for the flight watcher."""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WATCHER_DIR = os.path.join(BASE_DIR, "flight-watcher")

if WATCHER_DIR not in sys.path:
    sys.path.insert(0, WATCHER_DIR)

from checker import main


if __name__ == "__main__":
    main()
