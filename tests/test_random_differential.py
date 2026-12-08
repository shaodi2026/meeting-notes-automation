"""Seeded randomized differential tests.

Random inputs are generated with fixed seeds and checked against
independent brute-force reference implementations written directly
in this file, so a regression in the library cannot silently agree
with itself.
"""
import random
import unittest
from datetime import date, timedelta

from meeting_notes_automation.actions import ActionItem, parse_deadline
from meeting_notes_automation.classifier import classify_text
from meeting_notes_automation.parser import parse_transcript
from meeting_notes_automation.tracker import ActionTracker

SEED = 20261209

# --- Reference classifier: keyword tables restated from the spec. ---
REF_DECISION = (
    "决定", "确定", "同意", "通过", "批准", "决议", "拍板", "定下来",
    "decide", "decided", "agreed", "agree", "approve", "approved",
    "decision", "resolved", "confirmed",
)
REF_RISK = (
    "风险", "阻塞", "延迟", "延期", "担忧", "问题", "隐患", "卡住",
    "risk", "issue", "blocker", "blocked", "delay", "delayed",
    "concern", "problem", "at risk",
)
REF_ACTION = (
    "待办", "负责", "跟进", "提交", "完成", "准备", "安排", "需要",
    "我来", "我会", "处理", "推进",
    "todo", "to-do", "action item", "follow up", "follow-up",
    "will prepare", "will submit", "will complete", "will handle",
    "assigned", "i will", "need to",
)


def reference_classify(text):
    lowered = text.lower()
    for category, keywords in (
        ("decision", REF_DECISION),
        ("risk", REF_RISK),
        ("action", REF_ACTION),
    ):
        for kw in keywords:
            if kw in lowered:
                return category
    return "discussion"


def reference_next_weekday(ref, target):
    # Brute force: walk forward one day at a time.
    cursor = ref
    while cursor.weekday() != target:
        cursor += timedelta(days=1)
    return cursor


class TestRandomClassifierDifferential(unittest.TestCase):
    def test_random_texts_match_reference(self):
        rng = random.Random(SEED)
        fragments = [
            "决定", "同意", "风险", "问题", "负责", "提交", "需要",
            "decided", "approved", "blocker", "delay", "follow up",
            "i will", "the plan", "looks good", "update", "meeting",
            "客户", "方案", "时间", "确认", "confirmed", "concern",
        ]
        for _ in range(600):
            text = " ".join(rng.choice(fragments) for _ in range(rng.randint(1, 5)))
            self.assertEqual(classify_text(text), reference_classify(text), msg=text)


class TestRandomParserRoundtrip(unittest.TestCase):
    def test_random_transcripts_roundtrip(self):
        rng = random.Random(SEED + 1)
        speakers = ["Alice", "Bob", "Carol", "Dave", "王小明", "李华"]
        words = ["plan", "update", "review", "ship", "notes", "beta", "design"]
        for _ in range(120):
            expected = []
            lines = []
            for _ in range(rng.randint(1, 8)):
                speaker = rng.choice(speakers)
                content = " ".join(rng.choice(words) for _ in range(rng.randint(1, 4)))
                if rng.random() < 0.5:
                    ts = f"{rng.randint(0, 1):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}"
                    lines.append(f"[{ts}] {speaker}: {content}")
                else:
                    ts = None
                    lines.append(f"{speaker}: {content}")
                expected.append((speaker, content, ts))
            parsed = parse_transcript("\n".join(lines))
            self.assertEqual(len(parsed), len(expected))
            for got, (speaker, content, ts) in zip(parsed, expected):
                self.assertEqual(got.speaker, speaker)
                self.assertEqual(got.content, content)
                self.assertEqual(got.timestamp, ts)


class TestRandomDeadlineDifferential(unittest.TestCase):
    def test_random_full_dates(self):
        rng = random.Random(SEED + 2)
        ref = date(2026, 12, 14)
        for _ in range(200):
            target = date(rng.randint(2025, 2028), rng.randint(1, 12), rng.randint(1, 28))
            text = f"please finish by {target.isoformat()} thanks"
            self.assertEqual(parse_deadline(text, ref), target)

    def test_random_short_dates(self):
        rng = random.Random(SEED + 3)
        ref = date(2026, 12, 14)
        for _ in range(200):
            month, day = rng.randint(1, 12), rng.randint(1, 28)
            text = f"截止 {month:02d}-{day:02d} 提交"
            self.assertEqual(parse_deadline(text, ref), date(2026, month, day))

    def test_random_weekday_expressions(self):
        rng = random.Random(SEED + 4)
        cn = ["一", "二", "三", "四", "五", "六", "日"]
        for _ in range(150):
            ref = date(2026, 1, 1) + timedelta(days=rng.randint(0, 360))
            target = rng.randint(0, 6)
            text = f"本周{cn[target]}前完成"
            expected = reference_next_weekday(ref, target)
            self.assertEqual(parse_deadline(text, ref), expected, msg=f"{ref} {text}")


class TestRandomTrackerDifferential(unittest.TestCase):
    def test_random_overdue_matches_brute_force(self):
        rng = random.Random(SEED + 5)
        today = date(2026, 12, 20)
        for _ in range(100):
            items = []
            for i in range(rng.randint(0, 10)):
                deadline = None
                if rng.random() < 0.8:
                    deadline = today + timedelta(days=rng.randint(-15, 15))
                items.append(
                    ActionItem(
                        task=f"task {i}",
                        owner=rng.choice(["Alice", "Bob", "Unassigned"]),
                        deadline=deadline,
                        status=rng.choice(["pending", "in_progress", "done"]),
                    )
                )
            expected_ids = [
                item.id
                for item in items
                if item.status != "done"
                and item.deadline is not None
                and item.deadline < today
            ]
            tracker = ActionTracker([ActionItem(**vars(i)) for i in items])
            # IDs are assigned by the tracker in insertion order.
            expected_ids = [
                idx + 1
                for idx, item in enumerate(items)
                if item.status != "done"
                and item.deadline is not None
                and item.deadline < today
            ]
            got = [a.id for a in tracker.overdue_items(today)]
            self.assertEqual(got, expected_ids)
            newly = tracker.mark_overdue(today)
            self.assertEqual([a.id for a in newly], expected_ids)
            for action_id in expected_ids:
                self.assertEqual(tracker.get(action_id).status, "overdue")

    def test_random_csv_roundtrip(self):
        rng = random.Random(SEED + 6)
        for _ in range(60):
            items = []
            for i in range(rng.randint(0, 6)):
                deadline = date(2026, rng.randint(1, 12), rng.randint(1, 28))
                items.append(
                    ActionItem(
                        task=f"task {i} review",
                        owner=rng.choice(["Alice", "Bob", "Carol"]),
                        deadline=deadline if rng.random() < 0.7 else None,
                        status=rng.choice(["pending", "in_progress", "done", "overdue"]),
                    )
                )
            tracker = ActionTracker(items)
            restored = ActionTracker.from_csv_string(tracker.to_csv_string())
            self.assertEqual(restored.to_csv_string(), tracker.to_csv_string())


if __name__ == "__main__":
    unittest.main()
