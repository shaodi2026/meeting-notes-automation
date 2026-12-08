"""Transcript parsing for meeting-notes-automation.

Supports two line formats:
  1. ``Speaker: content``
  2. ``[00:12:30] Speaker: content`` (also ``[12:30]``)

A full-width colon (：) is accepted as the speaker separator.
Lines without a speaker prefix are treated as continuations of the
previous utterance; leading lines without a speaker are skipped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_TIMESTAMP_RE = re.compile(
    r"^\s*\[(?P<ts>\d{1,2}:\d{2}(?::\d{2})?)\]\s*"
    r"(?P<speaker>[^:：\[\]]{1,40}?)\s*[:：]\s*(?P<content>.*)$"
)
_SPEAKER_RE = re.compile(
    r"^\s*(?P<speaker>[^:：\[\]]{1,40}?)\s*[:：]\s*(?P<content>.*)$"
)


@dataclass
class Utterance:
    speaker: str
    content: str
    timestamp: str | None = None
    line_no: int = 0

    @property
    def seconds(self) -> int | None:
        """Timestamp converted to seconds from start, or None."""
        if self.timestamp is None:
            return None
        parts = [int(p) for p in self.timestamp.split(":")]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        if len(parts) == 2:
            return parts[0] * 60 + parts[1]
        return None


def parse_transcript(text: str) -> list[Utterance]:
    """Parse raw transcript text into a list of Utterance objects."""
    utterances: list[Utterance] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        match = _TIMESTAMP_RE.match(line)
        if match:
            utterances.append(
                Utterance(
                    speaker=match.group("speaker").strip(),
                    content=match.group("content").strip(),
                    timestamp=match.group("ts"),
                    line_no=idx,
                )
            )
            continue
        match = _SPEAKER_RE.match(line)
        # Guard against plain sentences containing a colon far into the
        # line: a speaker name should be short and contain no spaces
        # beyond a single separator for two-word names, and the line
        # must not start with a bracket.
        if match and _looks_like_speaker(match.group("speaker")):
            utterances.append(
                Utterance(
                    speaker=match.group("speaker").strip(),
                    content=match.group("content").strip(),
                    timestamp=None,
                    line_no=idx,
                )
            )
            continue
        if utterances:
            prev = utterances[-1]
            prev.content = (prev.content + " " + line).strip()
    return utterances


def _looks_like_speaker(candidate: str) -> bool:
    name = candidate.strip()
    if not name or len(name) > 30:
        return False
    if name.startswith("["):
        return False
    # Reject candidates with sentence punctuation.
    if any(ch in name for ch in "，。！？.!?;；,"):
        return False
    # Allow at most 3 whitespace-separated tokens (e.g. "Mary Jane").
    if len(name.split()) > 3:
        return False
    return True


def speakers(utterances: list[Utterance]) -> list[str]:
    """Return distinct speakers in first-appearance order."""
    seen: list[str] = []
    for u in utterances:
        if u.speaker not in seen:
            seen.append(u.speaker)
    return seen
