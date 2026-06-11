# fligher

This repository is set up so the flight watcher runs from the repository root via the main entry point.

## Run the watcher

From the repository root, run:

```bash
python3 main.py
```

## Main files

- [main.py](main.py) — root entry point for the project
- [flight-watcher/checker.py](flight-watcher/checker.py) — flight scanning and email logic
- [flight-watcher/watchlist.yaml](flight-watcher/watchlist.yaml) — destinations and thresholds
