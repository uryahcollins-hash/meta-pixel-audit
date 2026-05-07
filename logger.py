import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

_LOG_DIR = "logs"
_LOG_FILE = os.path.join(_LOG_DIR, "audit.log")
_initialized = False


def _setup(level: str = "INFO") -> None:
    global _initialized
    if _initialized:
        return

    os.makedirs(_LOG_DIR, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(getattr(logging, level, logging.INFO))

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        _LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=3
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    _initialized = True


def configure(level: str = "INFO") -> None:
    _setup(level)


def get_logger(name: str) -> logging.Logger:
    _setup()
    return logging.getLogger(name)


class AuditLogger:
    def __init__(self, timestamp):
        self.timestamp = timestamp
        self.errors = []
        self.start_time = datetime.now()
        self.counts = {}

    def log_error(self, step, key, message):
        self.errors.append({"step": step, "key": key, "message": message})
        print(f"  [ERROR] Step {step} / {key}: {message}")

    def set_counts(self, **kwargs):
        self.counts.update(kwargs)

    def write(self, filename):
        end_time = datetime.now()
        status = "SUCCESS" if not self.errors else "COMPLETED WITH ERRORS"
        lines = [
            f"Meta Pixel Audit — Run Log",
            f"Start:  {self.start_time.isoformat()}",
            f"End:    {end_time.isoformat()}",
            f"Status: {status}",
            "",
            "--- Counts ---",
        ]
        for k, v in self.counts.items():
            lines.append(f"  {k}: {v}")
        lines.append("")
        if self.errors:
            lines.append("--- Errors ---")
            for e in self.errors:
                lines.append(f"  [{e['step']}] {e['key']}: {e['message']}")
        else:
            lines.append("No errors.")
        with open(filename, "w") as f:
            f.write("\n".join(lines))
        print(f"\nRun log saved: {filename}")
