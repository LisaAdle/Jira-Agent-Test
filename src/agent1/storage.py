from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class JsonStore:
    def __init__(self, base_dir: str) -> None:
        self.base_path = Path(base_dir)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.progress_path = self.base_path / "jira_test_progress.json"
        self.outbox_path = self.base_path / "agent2_handoff.jsonl"

    def load_progress(self) -> list[dict[str, Any]]:
        if not self.progress_path.exists():
            return []
        with self.progress_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []

    def save_progress(self, rows: list[dict[str, Any]]) -> None:
        with self.progress_path.open("w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2)

    def append_progress(self, row: dict[str, Any]) -> None:
        rows = self.load_progress()
        rows.append(row)
        self.save_progress(rows)

    def append_outbox(self, message: dict[str, Any]) -> None:
        with self.outbox_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(message) + "\n")
