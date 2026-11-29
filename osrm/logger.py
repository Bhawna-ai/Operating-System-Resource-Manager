"""Activity logging to logs/activity.log (override dir with OSRM_LOG_DIR)."""
import logging
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_configured = False


def log_path():
    return Path(os.environ.get("OSRM_LOG_DIR", ROOT / "logs")) / "activity.log"


def get_logger(name="osrm"):
    global _configured
    logger = logging.getLogger("osrm")
    if not _configured:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(path, encoding="utf-8")
        handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)s | %(module)s | %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
        _configured = True
    return logger
