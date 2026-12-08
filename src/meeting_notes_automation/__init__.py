"""meeting-notes-automation: turn raw transcripts into structured notes."""
from .actions import ActionItem, extract_actions, extract_owner, parse_deadline
from .classifier import (
    ACTION,
    DECISION,
    DISCUSSION,
    RISK,
    Point,
    classify_text,
    extract_points,
    group_points,
)
from .parser import Utterance, parse_transcript, speakers
from .report import generate_brief, generate_detailed
from .tracker import ActionTracker

__version__ = "1.0.0"

__all__ = [
    "ACTION",
    "DECISION",
    "DISCUSSION",
    "RISK",
    "ActionItem",
    "ActionTracker",
    "Point",
    "Utterance",
    "__version__",
    "classify_text",
    "extract_actions",
    "extract_owner",
    "extract_points",
    "generate_brief",
    "generate_detailed",
    "group_points",
    "parse_deadline",
    "parse_transcript",
    "speakers",
]
