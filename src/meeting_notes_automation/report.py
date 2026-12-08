"""Markdown meeting-notes generation: brief and detailed templates."""
from __future__ import annotations

from datetime import date

from .actions import ActionItem
from .classifier import ACTION, DECISION, DISCUSSION, RISK, Point, group_points
from .parser import Utterance, speakers


def _action_line(item: ActionItem) -> str:
    deadline = item.deadline.isoformat() if item.deadline else "no deadline"
    return f"- [{item.status}] {item.task} (owner: {item.owner}, due: {deadline})"


def _point_line(point: Point) -> str:
    prefix = f"[{point.timestamp}] " if point.timestamp else ""
    return f"- {prefix}{point.speaker}: {point.text}"


def generate_brief(
    points: list[Point],
    actions: list[ActionItem],
    title: str = "Meeting Notes",
    meeting_date: date | None = None,
) -> str:
    """Brief template: decisions, risks and action items only."""
    grouped = group_points(points)
    lines: list[str] = [f"# {title}", ""]
    if meeting_date is not None:
        lines.append(f"Date: {meeting_date.isoformat()}")
        lines.append("")
    lines.append("## Decisions")
    lines.append("")
    if grouped[DECISION]:
        lines.extend(_point_line(p) for p in grouped[DECISION])
    else:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Risks")
    lines.append("")
    if grouped[RISK]:
        lines.extend(_point_line(p) for p in grouped[RISK])
    else:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Action Items")
    lines.append("")
    if actions:
        lines.extend(_action_line(a) for a in actions)
    else:
        lines.append("- None recorded.")
    lines.append("")
    return "\n".join(lines)


def generate_detailed(
    utterances: list[Utterance],
    points: list[Point],
    actions: list[ActionItem],
    title: str = "Meeting Notes",
    meeting_date: date | None = None,
) -> str:
    """Detailed template: brief sections plus the full discussion log."""
    grouped = group_points(points)
    lines: list[str] = [f"# {title}", ""]
    if meeting_date is not None:
        lines.append(f"Date: {meeting_date.isoformat()}")
        lines.append("")
    names = speakers(utterances)
    lines.append(f"Participants: {', '.join(names) if names else 'none'}")
    lines.append("")
    lines.append("## Summary Counts")
    lines.append("")
    lines.append(f"- Decisions: {len(grouped[DECISION])}")
    lines.append(f"- Action points: {len(grouped[ACTION])}")
    lines.append(f"- Risks: {len(grouped[RISK])}")
    lines.append(f"- Discussion points: {len(grouped[DISCUSSION])}")
    lines.append("")
    lines.append("## Decisions")
    lines.append("")
    if grouped[DECISION]:
        lines.extend(_point_line(p) for p in grouped[DECISION])
    else:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Risks")
    lines.append("")
    if grouped[RISK]:
        lines.extend(_point_line(p) for p in grouped[RISK])
    else:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Action Items")
    lines.append("")
    if actions:
        lines.extend(_action_line(a) for a in actions)
    else:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Discussion Log")
    lines.append("")
    for p in grouped[DISCUSSION]:
        lines.append(_point_line(p))
    if not grouped[DISCUSSION]:
        lines.append("- None recorded.")
    lines.append("")
    lines.append("## Full Transcript Summary")
    lines.append("")
    for u in utterances:
        prefix = f"[{u.timestamp}] " if u.timestamp else ""
        lines.append(f"- {prefix}{u.speaker}: {u.content}")
    if not utterances:
        lines.append("- Empty transcript.")
    lines.append("")
    return "\n".join(lines)
