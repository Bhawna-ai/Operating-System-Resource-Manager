"""Python <-> Bash bridge. Scripts run without a shell (no injection) with a timeout."""
import shutil
import subprocess
from pathlib import Path

from .logger import get_logger

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
log = get_logger()


class BashIntegrationError(RuntimeError):
    pass


def run_script(name, *args, timeout=15):
    script = SCRIPTS / name
    if not script.is_file():
        raise BashIntegrationError(f"script not found: {name}")
    if shutil.which("bash") is None:
        raise BashIntegrationError("bash is not available on this system")
    try:
        cp = subprocess.run(["bash", str(script), *map(str, args)],
                            capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log.error("bash script %s timed out", name)
        raise BashIntegrationError(f"{name} timed out after {timeout}s") from None
    if cp.returncode != 0:
        log.error("bash script %s failed rc=%s: %s", name, cp.returncode, cp.stderr.strip())
        raise BashIntegrationError(f"{name} exited with code {cp.returncode}: {cp.stderr.strip()}")
    log.info("bash script %s ok", name)
    return cp.stdout
