"""Action-item tracking: CSV export, status updates, overdue marking."""
from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path

from .actions import ActionItem

VALID_STATUSES = ("pending", "in_progress", "done", "overdue")
CSV_FIELDS = ["id", "task", "owner", "deadline", "status"]


class ActionTracker:
    """Holds action items and manages their lifecycle."""

    def __init__(self, actions: list[ActionItem] | None = None) -> None:
        self._actions: list[ActionItem] = []
        for item in actions or []:
            self.add(item)

    def add(self, item: ActionItem) -> ActionItem:
        if item.id == 0:
            item.id = len(self._actions) + 1
        self._actions.append(item)
        return item

    @property
    def actions(self) -> list[ActionItem]:
        return list(self._actions)

    def __len__(self) -> int:
        return len(self._actions)

    def get(self, action_id: int) -> ActionItem:
        for item in self._actions:
            if item.id == action_id:
                return item
        raise KeyError(f"no action item with id {action_id}")

    def update_status(self, action_id: int, status: str) -> ActionItem:
        if status not in VALID_STATUSES:
            raise ValueError(
                f"invalid status {status!r}; expected one of {VALID_STATUSES}"
            )
        item = self.get(action_id)
        item.status = status
        return item

    def mark_overdue(self, today: date) -> list[ActionItem]:
        """Mark unfinished items whose deadline is before ``today``.

        Returns the list of items newly marked overdue. Items already
        done, or without a deadline, are never marked.
        """
        newly: list[ActionItem] = []
        for item in self._actions:
            if item.status == "done" or item.deadline is None:
                continue
            if item.deadline < today and item.status != "overdue":
                item.status = "overdue"
                newly.append(item)
        return newly

    def overdue_items(self, today: date) -> list[ActionItem]:
        return [
            item
            for item in self._actions
            if item.status != "done"
            and item.deadline is not None
            and item.deadline < today
        ]

    def to_csv_string(self) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for item in self._actions:
            writer.writerow(
                {
                    "id": item.id,
                    "task": item.task,
                    "owner": item.owner,
                    "deadline": item.deadline.isoformat() if item.deadline else "",
                    "status": item.status,
                }
            )
        return buffer.getvalue()

    def export_csv(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(self.to_csv_string(), encoding="utf-8", newline="")
        return target

    @classmethod
    def from_csv_string(cls, text: str) -> "ActionTracker":
        tracker = cls()
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            deadline_raw = (row.get("deadline") or "").strip()
            tracker.add(
                ActionItem(
                    task=row.get("task", ""),
                    owner=row.get("owner", "") or "Unassigned",
                    deadline=date.fromisoformat(deadline_raw) if deadline_raw else None,
                    status=row.get("status", "pending") or "pending",
                    id=int(row["id"]) if row.get("id") else 0,
                )
            )
        return tracker
