"""Lightweight append-only audit log of security-relevant events."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class AuditLog:
    def __init__(self, path: str = "security_audit.log") -> None:
        self.path = Path(path)

    def record(self, event: str, **fields: object) -> None:
        entry = {"ts": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
        with self.path.open("a") as fh:
            fh.write(json.dumps(entry) + "\n")
