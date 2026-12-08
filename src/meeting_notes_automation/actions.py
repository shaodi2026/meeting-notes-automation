"""Action-item extraction: owners and deadlines from utterances."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

from .classifier import ACTION, classify_text
from .parser import Utterance

UNASSIGNED = "Unassigned"

_AT_RE = re.compile(r"@([\w\u4e00-\u9fff][\w\u4e00-\u9fff\-]*)")
_BY_RE = re.compile(r"由\s*([\u4e00-\u9fffA-Za-z]{1,10}?)\s*(?:负责|跟进|完成|处理|推进)")
_OWNER_VERB_RE = re.compile(r"([\u4e00-\u9fff]{2,4}|[A-Z][a-z]+)\s*(?:负责|跟进)")
_ASSIGNED_RE = re.compile(r"assigned to\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", re.IGNORECASE)
_WILL_RE = re.compile(r"\b([A-Z][a-z]+)\s+will\b")
_SELF_RE = re.compile(r"我来|我会|我负责|I will|I'll", re.IGNORECASE)

_FULL_DATE_RE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
_CN_FULL_DATE_RE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")
_CN_SHORT_DATE_RE = re.compile(r"(?<!\d)(\d{1,2})月(\d{1,2})日")
_SHORT_DATE_RE = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})(?!\d)")

_WEEKDAY_CN = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}
_WEEKDAY_EN = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


@dataclass
class ActionItem:
    task: str
    owner: str = UNASSIGNED
    deadline: date | None = None
    status: str = "pending"
    speaker: str = ""
    timestamp: str | None = None
    id: int = 0


def extract_owner(text: str, speaker: str = "") -> str:
    """Extract an owner name from text, falling back to UNASSIGNED.

    A self-commitment (我来 / 我会 / I will) assigns the speaker.
    """
    m = _AT_RE.search(text)
    if m:
        return m.group(1)
    m = _BY_RE.search(text)
    if m:
        return m.group(1)
    m = _ASSIGNED_RE.search(text)
    if m:
        return m.group(1)
    m = _OWNER_VERB_RE.search(text)
    if m:
        return m.group(1)
    m = _WILL_RE.search(text)
    if m:
        return m.group(1)
    if speaker and _SELF_RE.search(text):
        return speaker
    return UNASSIGNED


def _next_weekday(ref: date, target: int) -> date:
    offset = (target - ref.weekday()) % 7
    return ref + timedelta(days=offset)


def parse_deadline(text: str, reference_date: date | None = None) -> date | None:
    """Parse a deadline from text relative to ``reference_date``.

    Supports YYYY-MM-DD, MM-DD, YYYY年M月D日, M月D日, 今天/明天/后天,
    本周X / 下周X / 周X / 星期X, today/tomorrow, weekday names and
    "next week". Returns None when nothing matches.
    """
    ref = reference_date or date.today()
    m = _FULL_DATE_RE.search(text)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = _CN_FULL_DATE_RE.search(text)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = _CN_SHORT_DATE_RE.search(text)
    if m:
        return date(ref.year, int(m.group(1)), int(m.group(2)))
    m = _SHORT_DATE_RE.search(text)
    if m:
        month, day = int(m.group(1)), int(m.group(2))
        if 1 <= month <= 12 and 1 <= day <= 31:
            return date(ref.year, month, day)
    if "后天" in text:
        return ref + timedelta(days=2)
    if "明天" in text or "tomorrow" in text.lower():
        return ref + timedelta(days=1)
    if "今天" in text or "today" in text.lower():
        return ref
    m = re.search(r"下(?:周|星期)([一二三四五六日天])", text)
    if m:
        return _next_weekday(ref, _WEEKDAY_CN[m.group(1)]) + timedelta(days=7)
    m = re.search(r"(?:本|这)?(?:周|星期)([一二三四五六日天])", text)
    if m:
        return _next_weekday(ref, _WEEKDAY_CN[m.group(1)])
    lowered = text.lower()
    m = re.search(r"next\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)", lowered)
    if m:
        return _next_weekday(ref, _WEEKDAY_EN[m.group(1)]) + timedelta(days=7)
    if "next week" in lowered or "下周" in text:
        return ref + timedelta(days=7)
    m = re.search(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", lowered)
    if m:
        return _next_weekday(ref, _WEEKDAY_EN[m.group(1)])
    return None


def extract_actions(
    utterances: list[Utterance], reference_date: date | None = None
) -> list[ActionItem]:
    """Build action items from utterances classified as actions.

    An utterance also qualifies when it names an owner with an
    explicit pattern (@name / 由X负责 / assigned to X), even if the
    classifier labelled it discussion.
    """
    actions: list[ActionItem] = []
    for u in utterances:
        owner = extract_owner(u.content, speaker=u.speaker)
        is_action = classify_text(u.content) == ACTION
        explicit_owner = owner != UNASSIGNED and not (
            owner == u.speaker and _SELF_RE.search(u.content) and not is_action
        )
        if not is_action and not explicit_owner:
            continue
        actions.append(
            ActionItem(
                task=u.content,
                owner=owner,
                deadline=parse_deadline(u.content, reference_date),
                speaker=u.speaker,
                timestamp=u.timestamp,
                id=len(actions) + 1,
            )
        )
    return actions
