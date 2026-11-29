import logging
import os
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

log = logging.getLogger("stark")
log.setLevel(logging.INFO)
log.propagate = False

if not log.handlers:
    if os.getenv("STARK_NO_LOG"):
        log.addHandler(logging.NullHandler())
    else:
        handler = logging.FileHandler(LOG_DIR / "stark.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s", "%Y-%m-%d %H:%M:%S"))
        log.addHandler(handler)