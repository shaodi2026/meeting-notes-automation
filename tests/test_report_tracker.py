import tempfile
import unittest
from datetime import date
from pathlib import Path

from meeting_notes_automation.actions import ActionItem, extract_actions
from meeting_notes_automation.classifier import extract_points
from meeting_notes_automation.parser import parse_transcript
from meeting_notes_automation.report import generate_brief, generate_detailed
from meeting_notes_automation.tracker import ActionTracker

REF = date(2026, 12, 14)
TRANSCRIPT = (
    "[00:01:00] Alice: We decided to launch the beta\n"
    "[00:02:00] Bob: The payment delay is a risk\n"
    "[00:03:00] Carol: @Dave please prepare notes by 2026-12-18\n"
    "[00:04:00] Dave: The demo flow feels smooth"
)


class TestReports(unittest.TestCase):
    def setUp(self):
        self.utterances = parse_transcript(TRANSCRIPT)
        self.points = extract_points(self.utterances)
        self.actions = extract_actions(self.utterances, reference_date=REF)

    def test_brief_contains_sections(self):
        text = generate_brief(self.points, self.actions, meeting_date=REF)
        self.assertIn("# Meeting Notes", text)
        self.assertIn("## Decisions", text)
        self.assertIn("## Risks", text)
        self.assertIn("## Action Items", text)
        self.assertIn("owner: Dave", text)

    def test_brief_excludes_discussion_log(self):
        text = generate_brief(self.points, self.actions)
        self.assertNotIn("Discussion Log", text)

    def test_detailed_contains_transcript(self):
        text = generate_detailed(self.utterances, self.points, self.actions)
        self.assertIn("## Full Transcript Summary", text)
        self.assertIn("Participants: Alice, Bob, Carol, Dave", text)
        self.assertIn("Decisions: 1", text)

    def test_empty_transcript_reports(self):
        brief = generate_brief([], [])
        self.assertIn("- None recorded.", brief)
        detailed = generate_detailed([], [], [])
        self.assertIn("- Empty transcript.", detailed)


class TestTracker(unittest.TestCase):
    def make_tracker(self):
        return ActionTracker(
            [
                ActionItem(task="Prepare notes", owner="Dave", deadline=date(2026, 12, 18)),
                ActionItem(task="Ship beta", owner="Alice", deadline=date(2026, 12, 25)),
                ActionItem(task="Old task", owner="Bob", deadline=date(2026, 12, 10), status="done"),
            ]
        )

    def test_csv_header_and_rows(self):
        csv_text = self.make_tracker().to_csv_string()
        lines = csv_text.strip().splitlines()
        self.assertEqual(lines[0], "id,task,owner,deadline,status")
        self.assertEqual(lines[1], "1,Prepare notes,Dave,2026-12-18,pending")

    def test_update_status(self):
        tracker = self.make_tracker()
        tracker.update_status(1, "in_progress")
        self.assertEqual(tracker.get(1).status, "in_progress")

    def test_invalid_status_rejected(self):
        tracker = self.make_tracker()
        with self.assertRaises(ValueError):
            tracker.update_status(1, "whatever")

    def test_unknown_id_raises(self):
        tracker = self.make_tracker()
        with self.assertRaises(KeyError):
            tracker.get(99)

    def test_mark_overdue(self):
        tracker = self.make_tracker()
        newly = tracker.mark_overdue(date(2026, 12, 20))
        self.assertEqual([a.id for a in newly], [1])
        self.assertEqual(tracker.get(1).status, "overdue")
        # Done items are never marked, future items stay pending.
        self.assertEqual(tracker.get(3).status, "done")
        self.assertEqual(tracker.get(2).status, "pending")

    def test_mark_overdue_idempotent(self):
        tracker = self.make_tracker()
        tracker.mark_overdue(date(2026, 12, 20))
        self.assertEqual(tracker.mark_overdue(date(2026, 12, 20)), [])

    def test_csv_roundtrip(self):
        tracker = self.make_tracker()
        restored = ActionTracker.from_csv_string(tracker.to_csv_string())
        self.assertEqual(len(restored), 3)
        self.assertEqual(restored.get(2).owner, "Alice")
        self.assertEqual(restored.get(2).deadline, date(2026, 12, 25))

    def test_export_csv_file(self):
        tracker = self.make_tracker()
        with tempfile.TemporaryDirectory() as tmp:
            path = tracker.export_csv(Path(tmp) / "actions.csv")
            content = path.read_text(encoding="utf-8")
        self.assertIn("Prepare notes", content)

    def test_task_with_comma_quoted(self):
        tracker = ActionTracker([ActionItem(task="Review, then ship", owner="A")])
        csv_text = tracker.to_csv_string()
        self.assertIn('"Review, then ship"', csv_text)


if __name__ == "__main__":
    unittest.main()
