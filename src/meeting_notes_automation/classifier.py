"""Rule-based classification of utterances into meeting point categories."""
from __future__ import annotations

from dataclasses import dataclass

from .parser import Utterance

DECISION = "decision"
ACTION = "action"
RISK = "risk"
DISCUSSION = "discussion"

DECISION_KEYWORDS = (
    "决定", "确定", "同意", "通过", "批准", "决议", "拍板", "定下来",
    "decide", "decided", "agreed", "agree", "approve", "approved",
    "decision", "resolved", "confirmed",
)
RISK_KEYWORDS = (
    "风险", "阻塞", "延迟", "延期", "担忧", "问题", "隐患", "卡住",
    "risk", "issue", "blocker", "blocked", "delay", "delayed",
    "concern", "problem", "at risk",
)
ACTION_KEYWORDS = (
    "待办", "负责", "跟进", "提交", "完成", "准备", "安排", "需要",
    "我来", "我会", "处理", "推进",
    "todo", "to-do", "action item", "follow up", "follow-up",
    "will prepare", "will submit", "will complete", "will handle",
    "assigned", "i will", "need to",
)

# Priority order when several categories match the same utterance.
_PRIORITY = (DECISION, RISK, ACTION)


@dataclass
class Point:
    category: str
    text: str
    speaker: str
    timestamp: str | None = None
    line_no: int = 0


def _contains(text_lower: str, keywords: tuple[str, ...]) -> bool:
    return any(kw in text_lower for kw in keywords)


def classify_text(text: str) -> str:
    """Classify a single piece of text into one of the four categories."""
    lowered = text.lower()
    checks = {
        DECISION: DECISION_KEYWORDS,
        RISK: RISK_KEYWORDS,
        ACTION: ACTION_KEYWORDS,
    }
    for category in _PRIORITY:
        if _contains(lowered, checks[category]):
            return category
    return DISCUSSION


def classify_utterance(utterance: Utterance) -> Point:
    return Point(
        category=classify_text(utterance.content),
        text=utterance.content,
        speaker=utterance.speaker,
        timestamp=utterance.timestamp,
        line_no=utterance.line_no,
    )


def extract_points(utterances: list[Utterance]) -> list[Point]:
    """Classify every utterance into a Point, preserving order."""
    return [classify_utterance(u) for u in utterances]


def group_points(points: list[Point]) -> dict[str, list[Point]]:
    """Group points by category; all four keys are always present."""
    grouped: dict[str, list[Point]] = {
        DECISION: [], ACTION: [], RISK: [], DISCUSSION: [],
    }
    for p in points:
        grouped[p.category].append(p)
    return grouped
